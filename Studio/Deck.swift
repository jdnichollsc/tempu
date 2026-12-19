import AppKit

// tempu-deck://<command> from a stream controller. Only these names reach the page.
private let deckCommands: Set<String> = [
  "open", "record", "play", "start", "back4", "next4", "loop", "undo", "redo", "keep", "discard",
  "compare", "send", "dictate", "save", "export", "mixer", "recover",
]
extension Host {
  func application(_ application: NSApplication, open urls: [URL]) {
    guard let url = urls.last, url.scheme == "tempu-deck", let name = url.host,
      deckCommands.contains(name)
    else { return }
    deliver(name, 60)
  }
  // A key that also launches the app arrives before the page exists: wait up to 30 s for it.
  private func deliver(_ name: String, _ tries: Int) {
    let later = {
      if tries > 0 {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.deliver(name, tries - 1) }
      } else {
        NSLog("deck %@ -> dropped, page never became ready", name)
      }
    }
    guard web != nil else { return later() }
    window?.makeKeyAndOrderFront(nil)
    if name == "open" { return }
    web.evaluateJavaScript("window.deckReady ? deckCommand('\(name)') : 'starting'") {
      result, error in
      let answer = (result as? String) ?? error?.localizedDescription ?? "not ready"
      if result as? String == nil || answer == "starting" { return later() }
      NSLog("deck %@ -> %@", name, answer)
    }
  }
}
