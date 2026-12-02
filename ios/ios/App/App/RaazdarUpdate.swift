import Foundation
import Capacitor
import CryptoKit

/// Signed instant updates for the iPhone app (the twin of Android's Ota.kt).
///
/// The app's code ships inside the app. Newer code can be installed without an App Store update, but ONLY
/// if it comes with a manifest signed by Raazdar's update key (made on GitHub; the server never has it) and
/// every file matches the SHA-256 in that manifest. A hacked server can't make iPhones run altered code.
/// The web code downloads the files (one at a time) and hands them here; this code checks and stores them.
/// A new version is used from the next start; if it fails to start twice, the iPhone goes back to the
/// version inside the app. Older or equal versions are refused.
final class UpdateStore {
    static let shared = UpdateStore()
    static let api = 1
    /// The update key's public half (SubjectPublicKeyInfo, DER, base64). Empty = instant updates off.
    static let pubKey = "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEpZY3kXVWasXtb/Xn3L5B3qKnFi/6lBsUuq2T6+TilYcVO6mZG16ASOGLdCbtt3pMrUoUgNrn7H5+0pBj174Ogw=="

    private let fm = FileManager.default
    private let d = UserDefaults.standard
    private var pending: [String: Any]?
    private(set) var activeSeq: Int64 = 0
    private(set) var activeVersion = ""

    private var root: URL {
        let base = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        return base.appendingPathComponent("ota", isDirectory: true)
    }
    private var cur: URL { root.appendingPathComponent("current", isDirectory: true) }
    private var next: URL { root.appendingPathComponent("next", isDirectory: true) }
    private var stage: URL { root.appendingPathComponent("stage", isDirectory: true) }

    var enabled: Bool { !UpdateStore.pubKey.isEmpty }

    lazy var builtinSeq: Int64 = {
        guard let u = Bundle.main.url(forResource: "ota-base", withExtension: "json", subdirectory: "public"),
              let data = try? Data(contentsOf: u),
              let o = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return 0 }
        return (o["seq"] as? NSNumber)?.int64Value ?? 0
    }()

    private func valid(_ name: String) -> Bool {
        return name.range(of: "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", options: .regularExpression) != nil
    }

    private func sha256(_ data: Data) -> String {
        return SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    private func sigOk(_ text: String, _ sigB64: String) -> Bool {
        guard enabled,
              let keyData = Data(base64Encoded: UpdateStore.pubKey),
              let sigData = Data(base64Encoded: sigB64.trimmingCharacters(in: .whitespacesAndNewlines), options: .ignoreUnknownCharacters),
              let key = try? P256.Signing.PublicKey(derRepresentation: keyData),
              let sig = try? P256.Signing.ECDSASignature(derRepresentation: sigData) else { return false }
        return key.isValidSignature(sig, for: Data(text.utf8))
    }

    private func manifestOk(_ text: String, _ sig: String) -> [String: Any]? {
        guard sigOk(text, sig),
              let m = try? JSONSerialization.jsonObject(with: Data(text.utf8)) as? [String: Any],
              (m["platform"] as? String) == "ios", (m["v"] as? NSNumber)?.intValue == 1,
              let files = m["files"] as? [String: Any], files["index.html"] != nil else { return nil }
        for k in files.keys where !valid(k) { return nil }
        return m
    }

    private func seqOf(_ m: [String: Any]) -> Int64 { return (m["seq"] as? NSNumber)?.int64Value ?? 0 }
    private func minNative(_ m: [String: Any]) -> Int { return (m["min_native"] as? NSNumber)?.intValue ?? 1 }

    /// The signature AND every file's hash, every time it's used.
    private func verifyDir(_ dir: URL) -> [String: Any]? {
        guard let text = try? String(contentsOf: dir.appendingPathComponent("manifest.json"), encoding: .utf8),
              let sig = try? String(contentsOf: dir.appendingPathComponent("manifest.sig"), encoding: .utf8),
              let m = manifestOk(text, sig), let files = m["files"] as? [String: Any] else { return nil }
        for (k, v) in files {
            guard let e = v as? [String: Any], let want = e["sha256"] as? String,
                  let data = try? Data(contentsOf: dir.appendingPathComponent("files").appendingPathComponent(k)),
                  sha256(data) == want else { return nil }
        }
        return m
    }

    private func discard() {
        try? fm.removeItem(at: cur)
        activeSeq = 0; activeVersion = ""
        d.set(0, forKey: "ota_trial"); d.set(false, forKey: "ota_confirmed")
    }

    /// Once at start-up, before the web view loads: the folder to load the app from, or nil for the built-in one.
    func bootDirectory() -> URL? {
        if fm.fileExists(atPath: next.path) {
            try? fm.removeItem(at: cur)
            if (try? fm.moveItem(at: next, to: cur)) != nil {
                d.set(0, forKey: "ota_trial"); d.set(false, forKey: "ota_confirmed"); d.removeObject(forKey: "ota_next_seq")
            }
        }
        guard enabled, fm.fileExists(atPath: cur.path) else { return nil }
        guard let m = verifyDir(cur) else { discard(); return nil }
        let seq = seqOf(m)
        if seq <= builtinSeq || minNative(m) > UpdateStore.api { discard(); return nil }
        if !d.bool(forKey: "ota_confirmed") {
            let t = d.integer(forKey: "ota_trial")
            if t >= 2 { d.set(NSNumber(value: seq), forKey: "ota_bad"); discard(); return nil } // didn't start twice: go back
            d.set(t + 1, forKey: "ota_trial")
        }
        activeSeq = seq; activeVersion = (m["version"] as? String) ?? ""
        return cur.appendingPathComponent("files", isDirectory: true)
    }

    func confirm() { if activeSeq > 0 { d.set(true, forKey: "ota_confirmed"); d.set(0, forKey: "ota_trial") } }

    private func newestSeq() -> Int64 {
        let n = (d.object(forKey: "ota_next_seq") as? NSNumber)?.int64Value ?? 0
        return max(builtinSeq, activeSeq, n)
    }
    private var badSeq: Int64 { return (d.object(forKey: "ota_bad") as? NSNumber)?.int64Value ?? 0 }

    func info() -> String {
        let o: [String: Any] = ["api": UpdateStore.api, "enabled": enabled, "seq": NSNumber(value: newestSeq()), "bad": NSNumber(value: badSeq), "version": activeVersion]
        guard let data = try? JSONSerialization.data(withJSONObject: o) else { return "{}" }
        return String(data: data, encoding: .utf8) ?? "{}"
    }

    func begin(_ text: String, _ sig: String) -> Bool {
        guard let m = manifestOk(text, sig) else { return false }
        let seq = seqOf(m)
        if seq <= newestSeq() || seq == badSeq || minNative(m) > UpdateStore.api { return false }
        try? fm.removeItem(at: stage)
        do {
            try fm.createDirectory(at: stage.appendingPathComponent("files"), withIntermediateDirectories: true)
            try text.write(to: stage.appendingPathComponent("manifest.json"), atomically: true, encoding: .utf8)
            try sig.trimmingCharacters(in: .whitespacesAndNewlines).write(to: stage.appendingPathComponent("manifest.sig"), atomically: true, encoding: .utf8)
        } catch { return false }
        pending = m
        return true
    }

    func put(_ name: String, _ b64: String) -> Bool {
        guard let m = pending, valid(name), let files = m["files"] as? [String: Any],
              let e = files[name] as? [String: Any], let want = e["sha256"] as? String,
              let data = Data(base64Encoded: b64, options: .ignoreUnknownCharacters), sha256(data) == want else { return false }
        return (try? data.write(to: stage.appendingPathComponent("files").appendingPathComponent(name), options: .atomic)) != nil
    }

    func commit() -> Bool {
        guard let m = pending, verifyDir(stage) != nil else { try? fm.removeItem(at: stage); return false }
        try? fm.removeItem(at: next)
        guard (try? fm.moveItem(at: stage, to: next)) != nil else { return false }
        var u = next
        var rv = URLResourceValues(); rv.isExcludedFromBackup = true
        try? u.setResourceValues(rv)
        d.set(NSNumber(value: seqOf(m)), forKey: "ota_next_seq")
        pending = nil
        return true
    }
}

/// The web code's side of signed instant updates (calls arrive one at a time, in order).
@objc(RaazdarUpdatePlugin)
public class RaazdarUpdatePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "RaazdarUpdatePlugin"
    public let jsName = "RaazdarUpdate"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "info", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "begin", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "put", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "commit", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "ok", returnType: CAPPluginReturnPromise)
    ]
    private let q = DispatchQueue(label: "app.raazdar.update")

    @objc func info(_ call: CAPPluginCall) { q.async { call.resolve(["json": UpdateStore.shared.info()]) } }
    @objc func begin(_ call: CAPPluginCall) {
        let text = call.getString("manifest") ?? "", sig = call.getString("sig") ?? ""
        q.async { call.resolve(["ok": UpdateStore.shared.begin(text, sig)]) }
    }
    @objc func put(_ call: CAPPluginCall) {
        let name = call.getString("name") ?? "", data = call.getString("b64") ?? ""
        q.async { call.resolve(["ok": UpdateStore.shared.put(name, data)]) }
    }
    @objc func commit(_ call: CAPPluginCall) { q.async { call.resolve(["ok": UpdateStore.shared.commit()]) } }
    @objc func ok(_ call: CAPPluginCall) { q.async { UpdateStore.shared.confirm(); call.resolve() } }
}
