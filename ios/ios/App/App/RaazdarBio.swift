import Foundation
import Capacitor
import LocalAuthentication
import Security

/// Face ID / Touch ID unlock for Raazdar (the iPhone twin of Android's Bio.kt).
///
/// The passcode is saved in the iPhone keychain with an access rule that only lets it out after
/// Face ID or Touch ID on THIS iPhone (`.biometryCurrentSet`). If anyone adds a face or fingerprint,
/// iOS destroys the item and the app reports "changed". It is never synced to iCloud or put in a
/// backup (`WhenPasscodeSetThisDeviceOnly`), and it is deleted on erase, panic, sign-out and
/// passcode change (the web app calls `off`).
///
/// Replies match Android: {kind: "enrolled" | "pass" (+pass) | "cancel" | "changed" | "off" | "error"}.
@objc(RaazdarBioPlugin)
public class RaazdarBioPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "RaazdarBioPlugin"
    public let jsName = "RaazdarBio"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "status", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "enroll", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "unlock", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "off", returnType: CAPPluginReturnPromise)
    ]

    private let service = "app.raazdar.bio"
    private let account = "passcode"
    private let flagKey = "rz_bio_on"
    private let installKey = "rz_installed"

    public override func load() {
        // The keychain survives deleting the app, settings don't. On a fresh install, remove
        // anything an earlier install may have left behind.
        let d = UserDefaults.standard
        if !d.bool(forKey: installKey) {
            clear()
            d.set(true, forKey: installKey)
        }
    }

    // MARK: - helpers

    private func baseQuery() -> [String: Any] {
        return [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account
        ]
    }

    private func clear() {
        SecItemDelete(baseQuery() as CFDictionary)
        UserDefaults.standard.set(false, forKey: flagKey)
    }

    private func biometry() -> (ok: Bool, kind: String) {
        let c = LAContext()
        var e: NSError?
        let ok = c.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &e)
        var kind = "none"
        if c.biometryType == .faceID { kind = "face" } else if c.biometryType == .touchID { kind = "touch" }
        return (ok, kind)
    }

    /// Is the saved passcode still there? Asks without showing Face ID.
    private func itemPresent() -> Bool {
        let c = LAContext()
        c.interactionNotAllowed = true
        var q = baseQuery()
        q[kSecUseAuthenticationContext as String] = c
        q[kSecReturnAttributes as String] = true
        let s = SecItemCopyMatching(q as CFDictionary, nil)
        return s == errSecSuccess || s == errSecInteractionNotAllowed
    }

    private func replyKind(_ err: Error?) -> String {
        if let e = err as? LAError {
            switch e.code {
            case .userCancel, .systemCancel, .appCancel, .userFallback: return "cancel"
            default: return "error"
            }
        }
        return "error"
    }

    // MARK: - methods called from the app

    @objc func status(_ call: CAPPluginCall) {
        let b = biometry()
        let flag = UserDefaults.standard.bool(forKey: flagKey)
        let present = flag && itemPresent()
        call.resolve(["avail": b.ok, "kind": b.kind, "on": b.ok && present, "changed": flag && !present])
    }

    @objc func enroll(_ call: CAPPluginCall) {
        guard let pass = call.getString("pass"), !pass.isEmpty, let data = pass.data(using: .utf8) else {
            call.resolve(["kind": "error"]); return
        }
        let ctx = LAContext()
        ctx.localizedFallbackTitle = "" // Face ID / Touch ID only, no phone-passcode fallback
        ctx.evaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, localizedReason: "Turn on quick unlock for Raazdar") { ok, err in
            guard ok else { call.resolve(["kind": self.replyKind(err)]); return }
            var cfErr: Unmanaged<CFError>?
            guard let access = SecAccessControlCreateWithFlags(nil, kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly, .biometryCurrentSet, &cfErr) else {
                call.resolve(["kind": "error"]); return
            }
            SecItemDelete(self.baseQuery() as CFDictionary)
            var q = self.baseQuery()
            q[kSecValueData as String] = data
            q[kSecAttrAccessControl as String] = access
            q[kSecUseAuthenticationContext as String] = ctx
            if SecItemAdd(q as CFDictionary, nil) == errSecSuccess {
                UserDefaults.standard.set(true, forKey: self.flagKey)
                call.resolve(["kind": "enrolled"])
            } else {
                self.clear()
                call.resolve(["kind": "error"])
            }
        }
    }

    @objc func unlock(_ call: CAPPluginCall) {
        guard UserDefaults.standard.bool(forKey: flagKey) else { call.resolve(["kind": "off"]); return }
        guard itemPresent() else { clear(); call.resolve(["kind": "changed"]); return }
        let ctx = LAContext()
        ctx.localizedFallbackTitle = ""
        ctx.localizedReason = "Unlock Raazdar"
        DispatchQueue.global(qos: .userInitiated).async {
            var q = self.baseQuery()
            q[kSecReturnData as String] = true
            q[kSecMatchLimit as String] = kSecMatchLimitOne
            q[kSecUseAuthenticationContext as String] = ctx
            var out: AnyObject?
            let s = SecItemCopyMatching(q as CFDictionary, &out)
            switch s {
            case errSecSuccess:
                if let d = out as? Data, let p = String(data: d, encoding: .utf8) {
                    call.resolve(["kind": "pass", "pass": p])
                } else {
                    call.resolve(["kind": "error"])
                }
            case errSecUserCanceled:
                call.resolve(["kind": "cancel"])
            case errSecItemNotFound:
                self.clear()
                call.resolve(["kind": "changed"])
            default:
                call.resolve(["kind": "error"])
            }
        }
    }

    @objc func off(_ call: CAPPluginCall) {
        clear()
        call.resolve(["kind": "off"])
    }
}
