import SwiftUI
import WebKit

/// Embeds the live Firebase Hosting SVG Diagram Studio (identical across iPhone, iPad, and Web).
struct DiagramWebView: UIViewRepresentable {
    let urlString: String

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        // Hide the desktop-only device preview switcher inside native iOS/iPadOS shell
        let css = ".preview-toolbar #deviceSwitcher { display: none !important; } .viewport-stage { padding: 0 !important; } .app-frame { border: none !important; border-radius: 0 !important; max-width: 100% !important; box-shadow: none !important; }"
        let js = "var style = document.createElement('style'); style.innerHTML = '\(css)'; document.head.appendChild(style);"
        let script = WKUserScript(source: js, injectionTime: .atDocumentEnd, forMainFrameOnly: true)
        config.userContentController.addUserScript(script)

        let webView = WKWebView(frame: .zero, configuration: config)
        webView.allowsBackForwardNavigationGestures = true
        if let url = URL(string: urlString) {
            webView.load(URLRequest(url: url))
        }
        return webView
    }

    func updateUIView(_ uiView: WKWebView, context: Context) {}
}
