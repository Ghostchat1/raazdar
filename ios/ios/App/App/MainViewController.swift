import UIKit
import Capacitor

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
    }
}
