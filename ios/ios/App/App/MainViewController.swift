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
}

/// Camera / microphone status for calls, and a shortcut to Raazdar's page in the Settings app.
@objc(RaazdarSystemPlugin)
public class RaazdarSystemPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "RaazdarSystemPlugin"
    public let jsName = "RaazdarSystem"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "perm", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openSettings", returnType: CAPPluginReturnPromise)
    ]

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
