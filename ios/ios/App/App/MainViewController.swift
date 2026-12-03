import UIKit
import Capacitor
import AVFoundation

/// Raazdar's main screen: the standard Capacitor web view plus Raazdar's own native code.
class MainViewController: CAPBridgeViewController {
    /// Load the app from a verified signed update when one is installed (see RaazdarUpdate.swift).
    override open func instanceDescriptor() -> InstanceDescriptor {
        let descriptor = super.instanceDescriptor()
        if let dir = UpdateStore.shared.bootDirectory() {
            descriptor.appLocation = dir
        }
        return descriptor
    }

    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(RaazdarBioPlugin())
        bridge?.registerPluginInstance(RaazdarUpdatePlugin())
        bridge?.registerPluginInstance(RaazdarSystemPlugin())
    }

    override open func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        ScreenShield.protect(view.window)
    }
}

/// Screenshots, screen recordings and screen sharing of Raazdar come out blank, like Android's FLAG_SECURE.
/// iOS has no setting for this, so the app's window is drawn inside the layer of a "secure" text field
/// (the kind used for passwords), which iOS always leaves out of screenshots and recordings.
enum ScreenShield {
    private static var field: UITextField?

    static func protect(_ window: UIWindow?) {
        guard field == nil, let window = window, let host = window.layer.superlayer else { return }
        let f = UITextField()
        f.isSecureTextEntry = true
        f.isUserInteractionEnabled = false
        f.translatesAutoresizingMaskIntoConstraints = false
        window.addSubview(f)
        f.centerYAnchor.constraint(equalTo: window.centerYAnchor).isActive = true
        f.centerXAnchor.constraint(equalTo: window.centerXAnchor).isActive = true
        f.layoutIfNeeded()
        let secure: CALayer?
        if #available(iOS 17.0, *) { secure = f.layer.sublayers?.last } else { secure = f.layer.sublayers?.first }
        guard let s = secure else { f.removeFromSuperview(); return } // this iOS version works differently: leave things as they are
        host.addSublayer(f.layer)
        s.addSublayer(window.layer)
        field = f
    }
}

/// Camera / microphone status for calls, and a shortcut to Raazdar's page in the Settings app.
@objc(RaazdarSystemPlugin)
public class RaazdarSystemPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "RaazdarSystemPlugin"
    public let jsName = "RaazdarSystem"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "perm", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openSettings", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openUrl", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "share", returnType: CAPPluginReturnPromise)
    ]

    /// Web pages and WhatsApp (wa.me) links open in Safari / WhatsApp. Only https, http, mailto and tel.
    @objc func openUrl(_ call: CAPPluginCall) {
        guard let s = call.getString("url"), let u = URL(string: s), let scheme = u.scheme?.lowercased(),
              ["https", "http", "mailto", "tel"].contains(scheme) else { call.resolve(); return }
        DispatchQueue.main.async { UIApplication.shared.open(u); call.resolve() }
    }

    /// The iPhone's own share sheet (WhatsApp, Messages, Mail…).
    @objc func share(_ call: CAPPluginCall) {
        let text = call.getString("text") ?? ""
        DispatchQueue.main.async {
            guard let vc = self.bridge?.viewController else { call.resolve(); return }
            let sheet = UIActivityViewController(activityItems: [text], applicationActivities: nil)
            if let pop = sheet.popoverPresentationController { // iPad
                pop.sourceView = vc.view
                pop.sourceRect = CGRect(x: vc.view.bounds.midX, y: vc.view.bounds.midY, width: 1, height: 1)
                pop.permittedArrowDirections = []
            }
            vc.present(sheet, animated: true)
            call.resolve()
        }
    }

    /// "granted", "ask" (iOS will show its Allow box) or "blocked" (only Settings can fix it).
    @objc func perm(_ call: CAPPluginCall) {
        let type: AVMediaType = call.getString("kind") == "cam" ? .video : .audio
        var state = "ask"
        switch AVCaptureDevice.authorizationStatus(for: type) {
        case .authorized: state = "granted"
        case .denied, .restricted: state = "blocked"
        default: state = "ask"
        }
        call.resolve(["state": state])
    }

    @objc func openSettings(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
            call.resolve()
        }
    }
}
