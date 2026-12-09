// Picasso: the small window around picasso's local web page.
// Built on the teammate's own Mac the first time they run `picasso ui` (swiftc ships with Apple's Command Line Tools),
// so there is nothing to download, sign or approve. Everything real happens in picasso-ui.py and the picasso command.
//   Picasso            open the window (starts the local server if needed)
//   Picasso --icon DIR draw the app icon as PNGs into DIR (used once while building the app)
import Cocoa
import WebKit

let picassoHome = NSHomeDirectory() + "/.picasso"
let uiJsonPath = picassoHome + "/ui.json"

// ---------- the app icon: a soft tile with a glowing orb ----------
func drawIcon(_ s: CGFloat) {
    // dark tile with just the name, set in type
    let tile = NSRect(x: s * 0.06, y: s * 0.06, width: s * 0.88, height: s * 0.88)
    let tilePath = NSBezierPath(roundedRect: tile, xRadius: s * 0.2, yRadius: s * 0.2)
    if let bg = NSGradient(colors: [
        NSColor(calibratedRed: 0.10, green: 0.09, blue: 0.12, alpha: 1),
        NSColor(calibratedRed: 0.04, green: 0.04, blue: 0.06, alpha: 1)
    ]) {
        bg.draw(in: tilePath, angle: -90)
    }
    NSColor(calibratedWhite: 1, alpha: 0.12).setStroke()
    tilePath.lineWidth = max(1, s * 0.006)
    tilePath.stroke()

    let name = "picasso." as NSString
    var size = s * 0.2
    var attrs: [NSAttributedString.Key: Any] = [
        .font: NSFont.systemFont(ofSize: size, weight: .semibold),
        .foregroundColor: NSColor.white,
        .kern: -size * 0.02
    ]
    let maxW = s * 0.68
    let w = name.size(withAttributes: attrs).width
    if w > maxW {
        size *= maxW / w
        attrs[.font] = NSFont.systemFont(ofSize: size, weight: .semibold)
        attrs[.kern] = -size * 0.02
    }
    let box = name.size(withAttributes: attrs)
    name.draw(at: NSPoint(x: (s - box.width) / 2, y: (s - box.height) / 2), withAttributes: attrs)
}

func iconPNG(pixels: Int) -> Data? {
    guard let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: pixels, pixelsHigh: pixels, bitsPerSample: 8, samplesPerPixel: 4,
        hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    ) else { return nil }
    guard let ctx = NSGraphicsContext(bitmapImageRep: rep) else { return nil }
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = ctx
    drawIcon(CGFloat(pixels))
    NSGraphicsContext.restoreGraphicsState()
    return rep.representation(using: .png, properties: [:])
}

let args = CommandLine.arguments
if args.count >= 3 && args[1] == "--icon" {
    _ = NSApplication.shared
    let dir = args[2]
    try? FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true, attributes: nil)
    let sizes: [(String, Int)] = [
        ("icon_16x16", 16), ("icon_16x16@2x", 32), ("icon_32x32", 32), ("icon_32x32@2x", 64),
        ("icon_128x128", 128), ("icon_128x128@2x", 256), ("icon_256x256", 256), ("icon_256x256@2x", 512),
        ("icon_512x512", 512), ("icon_512x512@2x", 1024)
    ]
    for (name, px) in sizes {
        guard let data = iconPNG(pixels: px) else { exit(1) }
        do { try data.write(to: URL(fileURLWithPath: dir + "/" + name + ".png")) } catch { exit(1) }
    }
    exit(0)
}

// ---------- talking to the local server ----------
func serverURL() -> URL? {
    guard let data = FileManager.default.contents(atPath: uiJsonPath),
          let obj = (try? JSONSerialization.jsonObject(with: data, options: [])) as? [String: Any],
          let port = obj["port"] as? Int,
          let token = obj["token"] as? String else { return nil }
    return URL(string: "http://127.0.0.1:\(port)/?t=\(token)")
}

func pingURL() -> URL? {
    guard let data = FileManager.default.contents(atPath: uiJsonPath),
          let obj = (try? JSONSerialization.jsonObject(with: data, options: [])) as? [String: Any],
          let port = obj["port"] as? Int else { return nil }
    return URL(string: "http://127.0.0.1:\(port)/ping?beat=1")
}

/// Starts picasso's window server if it isn't running (the same thing `picasso ui` does). Blocks, so call it off the main thread.
func ensureServer() -> Bool {
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/bin/bash")
    p.arguments = ["-c", "\"$HOME/.picasso/picasso\" ui --no-window"]
    var env = ProcessInfo.processInfo.environment
    env["PATH"] = (env["PATH"] ?? "") + ":/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    p.environment = env
    p.standardOutput = FileHandle.nullDevice
    p.standardError = FileHandle.nullDevice
    do { try p.run() } catch { return false }
    p.waitUntilExit()
    return p.terminationStatus == 0 && serverURL() != nil
}

let waitHTML = """
<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;font:16px -apple-system,system-ui;color:#667085;background:linear-gradient(160deg,#f6f3fb,#f1f5fb 50%,#f7f3ee)">
<div style="text-align:center"><div style="width:64px;height:64px;margin:0 auto 18px;border-radius:50%;background:radial-gradient(circle at 34% 30%,#fff,#fde7ff 30%,#ffd2b8 60%,#bcd8ff);box-shadow:0 14px 30px -12px rgba(130,100,220,.55)"></div>Waking picasso up&hellip;</div></body></html>
"""

let problemHTML = """
<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;font:16px -apple-system,system-ui;color:#667085;background:linear-gradient(160deg,#f6f3fb,#f1f5fb 50%,#f7f3ee)">
<div style="text-align:center;max-width:380px;line-height:1.5"><div style="font-size:22px;font-weight:700;color:#15171c;margin-bottom:8px">Picasso couldn&rsquo;t start</div>
Trying again in a moment. If this stays, open Terminal and run <b>picasso update</b>, then <b>picasso ui</b>.</div></body></html>
"""

// ---------- the window ----------
/// A web view that lets the window be dragged from empty page space, like any Mac app.
final class DragWebView: WKWebView {
    var canDrag = false
    var lastDown: NSEvent?
    /// The top strip of the window always moves it, whatever the page is showing there.
    func inTopStrip(_ p: NSPoint) -> Bool {
        let fromTop = isFlipped ? p.y : bounds.height - p.y
        return fromTop >= 0 && fromTop < 12 && p.x >= 0 && p.x <= bounds.width
    }
    override func hitTest(_ point: NSPoint) -> NSView? {
        if inTopStrip(convert(point, from: superview)) { return self }
        return super.hitTest(point)
    }
    override func mouseDown(with event: NSEvent) {
        lastDown = event
        if event.clickCount == 1 && (canDrag || inTopStrip(convert(event.locationInWindow, from: nil))) { window?.performDrag(with: event); return }
        super.mouseDown(with: event)
    }
    /// The page saw the press land on empty space after all (its hover report was late): start the drag now, if the button is still down.
    func dragNow() {
        guard let ev = lastDown, ev.clickCount == 1, NSEvent.pressedMouseButtons & 1 == 1 else { return }
        window?.performDrag(with: ev)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKScriptMessageHandler {
    var window: NSWindow!
    var web: WKWebView!
    var beat: Timer?
    var misses = 0
    var recovering = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        NSApp.applicationIconImage = NSImage(size: NSSize(width: 512, height: 512), flipped: false) { _ in
            drawIcon(512)
            return true
        }
        buildMenu()

        let cfg = WKWebViewConfiguration()
        cfg.applicationNameForUserAgent = "PicassoApp"
        cfg.userContentController.add(self, name: "haptic")
        cfg.userContentController.add(self, name: "drag")
        web = DragWebView(frame: .zero, configuration: cfg)
        web.navigationDelegate = self
        web.autoresizingMask = [.width, .height]

        let style: NSWindow.StyleMask = [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView]
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1000, height: 740), styleMask: style, backing: .buffered, defer: false)
        window.title = "Picasso"
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.isMovableByWindowBackground = true
        window.minSize = NSSize(width: 760, height: 560)
        window.collectionBehavior = [.fullScreenPrimary]
        window.delegate = self
        window.contentView = web
        window.center()
        window.setFrameAutosaveName("PicassoMain")
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)

        web.loadHTMLString(waitHTML, baseURL: nil)
        connect()
        beat = Timer.scheduledTimer(withTimeInterval: 6, repeats: true) { [weak self] _ in self?.heartbeat() }
    }

    /// Start the server if needed, then show the page.
    func connect() {
        if recovering { return }
        recovering = true
        DispatchQueue.global(qos: .userInitiated).async {
            let ok = ensureServer()
            DispatchQueue.main.async {
                self.recovering = false
                if ok, let url = serverURL() {
                    self.misses = 0
                    self.web.load(URLRequest(url: url))
                } else {
                    self.web.loadHTMLString(problemHTML, baseURL: nil)
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) { self.connect() }
                }
            }
        }
    }

    /// Tells the server a window is still open (it quits by itself when none is and nothing is running).
    func heartbeat() {
        guard let url = pingURL() else { misses += 1; if misses >= 2 { connect() }; return }
        var req = URLRequest(url: url)
        req.timeoutInterval = 4
        URLSession.shared.dataTask(with: req) { _, resp, _ in
            DispatchQueue.main.async {
                if let r = resp as? HTTPURLResponse, r.statusCode == 200 {
                    self.misses = 0
                    // the server was restarted (an update): its address or token changed, so load the new page
                    if let cur = self.web.url, cur.host == "127.0.0.1", let want = serverURL(), cur != want {
                        self.web.load(URLRequest(url: want))
                    }
                } else {
                    self.misses += 1
                    if self.misses >= 2 { self.connect() }
                }
            }
        }.resume()
    }

    // Links to other websites open in the normal browser, never inside this window.
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if navigationAction.navigationType == .linkActivated, let url = navigationAction.request.url,
           let host = url.host, host != "127.0.0.1" {
            NSWorkspace.shared.open(url)
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { self.connect() }
    }

    func windowWillClose(_ notification: Notification) { NSApp.terminate(nil) }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { return true }

    @objc func reloadPage() { connect() }

    /// The page asks for a small trackpad tap (hovering a site, a search match).
    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        if message.name == "drag" {  // the pointer is over empty page space (1) or over something clickable (0)
            let v = message.body as? Int ?? 0
            if v == 2 { (web as? DragWebView)?.dragNow() } else { (web as? DragWebView)?.canDrag = v == 1 }
            return
        }
        if message.name == "haptic" {
            let firm = (message.body as? Int ?? 2) >= 2
            NSHapticFeedbackManager.defaultPerformer.perform(firm ? .levelChange : .alignment, performanceTime: .now)
        }
    }

    func buildMenu() {
        let main = NSMenu()

        let appItem = NSMenuItem()
        main.addItem(appItem)
        let appMenu = NSMenu()
        appItem.submenu = appMenu
        appMenu.addItem(withTitle: "About Picasso", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        appMenu.addItem(NSMenuItem.separator())
        appMenu.addItem(withTitle: "Hide Picasso", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        appMenu.addItem(NSMenuItem.separator())
        appMenu.addItem(withTitle: "Quit Picasso", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")

        let editItem = NSMenuItem()
        main.addItem(editItem)
        let edit = NSMenu(title: "Edit")
        editItem.submenu = edit
        edit.addItem(withTitle: "Undo", action: Selector(("undo:")), keyEquivalent: "z")
        edit.addItem(NSMenuItem.separator())
        edit.addItem(withTitle: "Cut", action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        edit.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        edit.addItem(withTitle: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        edit.addItem(withTitle: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")

        let viewItem = NSMenuItem()
        main.addItem(viewItem)
        let view = NSMenu(title: "View")
        viewItem.submenu = view
        let reload = NSMenuItem(title: "Reload", action: #selector(reloadPage), keyEquivalent: "r")
        reload.target = self
        view.addItem(reload)
        let fs = NSMenuItem(title: "Enter Full Screen", action: #selector(NSWindow.toggleFullScreen(_:)), keyEquivalent: "f")
        fs.keyEquivalentModifierMask = [.command, .control]
        view.addItem(fs)

        let winItem = NSMenuItem()
        main.addItem(winItem)
        let win = NSMenu(title: "Window")
        winItem.submenu = win
        win.addItem(withTitle: "Minimize", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
        win.addItem(withTitle: "Zoom", action: #selector(NSWindow.performZoom(_:)), keyEquivalent: "")
        win.addItem(withTitle: "Close", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")

        NSApp.mainMenu = main
        NSApp.windowsMenu = win
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.run()
