import SwiftUI

@main
struct HireTrackAIApp: App {
    @StateObject private var serverManager = ServerManager()

    var body: some Scene {
        WindowGroup {
            ContentView(serverManager: serverManager)
                #if os(macOS)
                .frame(minWidth: 960, minHeight: 680)
                #endif
        }
        #if os(macOS)
        .commands {
            CommandGroup(replacing: .newItem) {}
            CommandMenu("Server") {
                Button("Reload App") {
                    serverManager.triggerReload()
                }
                .keyboardShortcut("r", modifiers: .command)
            }
        }
        #endif
    }
}
