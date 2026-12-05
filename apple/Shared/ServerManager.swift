import Foundation
import SwiftUI
#if os(macOS)
import AppKit
#endif

@MainActor
final class ServerManager: ObservableObject {
    @Published var serverURLString: String {
        didSet {
            UserDefaults.standard.set(serverURLString, forKey: "hiretrack_server_url")
        }
    }
    @Published var isReady: Bool = false
    @Published var isChecking: Bool = false
    @Published var statusMessage: String = "Connecting to X Hiring..."
    @Published var reloadToken: UUID = UUID()

    #if os(macOS)
    private var backendProcess: Process?
    #endif

    #if os(macOS)
    static let defaultURLString = "http://127.0.0.1:8000"
    #else
    static let defaultURLString = "https://x-hiring.vercel.app"
    #endif

    init() {
        let saved = UserDefaults.standard.string(forKey: "hiretrack_server_url")
        if let saved, !saved.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            self.serverURLString = saved
        } else {
            self.serverURLString = Self.defaultURLString
        }

        #if os(macOS)
        NotificationCenter.default.addObserver(
            forName: NSApplication.willTerminateNotification,
            object: nil,
            queue: .main
        ) { [weak self] _ in
            Task { @MainActor [weak self] in
                self?.stopManagedBackend()
            }
        }
        #endif
    }

    var currentURL: URL? {
        URL(string: serverURLString.trimmingCharacters(in: .whitespacesAndNewlines))
    }

    func updateServerURL(_ raw: String) {
        var cleaned = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        if !cleaned.hasPrefix("http://") && !cleaned.hasPrefix("https://") {
            cleaned = "http://\(cleaned)"
        }
        while cleaned.hasSuffix("/") {
            cleaned.removeLast()
        }
        serverURLString = cleaned
        Task {
            await ensureConnected()
        }
    }

    func triggerReload() {
        reloadToken = UUID()
    }

    func ensureConnected() async {
        guard let baseURL = currentURL else {
            isReady = false
            statusMessage = "Invalid server URL."
            return
        }

        isChecking = true
        statusMessage = "Checking \(baseURL.absoluteString)..."

        if await pingHealth(baseURL: baseURL) {
            isReady = true
            isChecking = false
            statusMessage = "Connected"
            triggerReload()
            return
        }

        #if os(macOS)
        if isLocalhost(baseURL), startManagedBackendIfAvailable() {
            statusMessage = "Starting local X Hiring backend..."
            for _ in 0..<20 {
                try? await Task.sleep(nanoseconds: 350_000_000)
                if await pingHealth(baseURL: baseURL) {
                    isReady = true
                    isChecking = false
                    statusMessage = "Connected (local server)"
                    triggerReload()
                    return
                }
            }
        }
        #endif

        isReady = false
        isChecking = false
        #if os(macOS)
        statusMessage = "Server not reachable at \(baseURL.absoluteString). Start the backend or click Retry."
        #else
        statusMessage = "Cannot reach \(baseURL.absoluteString). Make sure your Mac server is running and check Server URL."
        #endif
    }

    private func pingHealth(baseURL: URL) async -> Bool {
        let healthURL = baseURL.appendingPathComponent("api/health")
        var request = URLRequest(url: healthURL)
        request.timeoutInterval = 2.0
        do {
            let (_, response) = try await URLSession.shared.data(for: request)
            if let http = response as? HTTPURLResponse {
                return (200..<300).contains(http.statusCode)
            }
            return false
        } catch {
            return false
        }
    }

    #if os(macOS)
    private func isLocalhost(_ url: URL) -> Bool {
        guard let host = url.host?.lowercased() else { return false }
        return host == "127.0.0.1" || host == "localhost"
    }

    private func startManagedBackendIfAvailable() -> Bool {
        if let proc = backendProcess, proc.isRunning {
            return true
        }

        guard let projectRoot = Bundle.main.object(forInfoDictionaryKey: "HireTrackProjectRoot") as? String else {
            return false
        }

        let rootURL = URL(fileURLWithPath: projectRoot)
        let backendDir = rootURL.appendingPathComponent("backend")
        let pythonURL = backendDir.appendingPathComponent(".venv/bin/python")
        guard FileManager.default.isExecutableFile(atPath: pythonURL.path) else {
            return false
        }

        let process = Process()
        process.executableURL = pythonURL
        process.currentDirectoryURL = backendDir
        process.arguments = ["-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
        process.standardOutput = Pipe()
        process.standardError = Pipe()

        do {
            try process.run()
            backendProcess = process
            return true
        } catch {
            return false
        }
    }

    func stopManagedBackend() {
        if let proc = backendProcess, proc.isRunning {
            proc.terminate()
        }
        backendProcess = nil
    }
    #endif
}
