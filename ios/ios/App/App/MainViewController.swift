import UIKit
import Capacitor

/// Raazdar's main screen: the standard Capacitor web view plus Raazdar's own native code.
class MainViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(RaazdarBioPlugin())
    }
}
