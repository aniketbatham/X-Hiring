import SwiftUI

struct ContentView: View {
    @ObservedObject var serverManager: ServerManager
    @State private var showServerSheet = false
    @State private var draftURL = ""

    var body: some View {
        NavigationStack {
            Group {
                if serverManager.isReady, let url = serverManager.currentURL {
                    HireTrackWebView(url: url, reloadToken: serverManager.reloadToken)
                        .ignoresSafeArea(edges: .bottom)
                } else {
                    VStack(spacing: 16) {
                        Image(systemName: serverManager.isChecking ? "bolt.horizontal.circle" : "wifi.exclamationmark")
                            .font(.system(size: 46))
                            .foregroundStyle(.blue)

                        Text("HireTrack AI")
                            .font(.title2.bold())

                        Text(serverManager.statusMessage)
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                            .multilineTextAlignment(.center)
                            .padding(.horizontal, 24)

                        if serverManager.isChecking {
                            ProgressView()
                                .padding(.top, 4)
                        } else {
                            HStack(spacing: 12) {
                                Button("Retry Connection") {
                                    Task {
                                        await serverManager.ensureConnected()
                                    }
                                }
                                .buttonStyle(.borderedProminent)

                                Button("Server URL") {
                                    draftURL = serverManager.serverURLString
                                    showServerSheet = true
                                }
                                .buttonStyle(.bordered)
                            }
                        }
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .padding()
                }
            }
            #if os(iOS)
            .navigationTitle("HireTrack AI")
            .navigationBarTitleDisplayMode(.inline)
            #endif
            .toolbar {
                ToolbarItemGroup(placement: .automatic) {
                    Button {
                        if serverManager.isReady {
                            serverManager.triggerReload()
                        } else {
                            Task {
                                await serverManager.ensureConnected()
                            }
                        }
                    } label: {
                        Label("Reload", systemImage: "arrow.clockwise")
                    }

                    Button {
                        draftURL = serverManager.serverURLString
                        showServerSheet = true
                    } label: {
                        Label("Server Settings", systemImage: "gearshape")
                    }
                }
            }
            .sheet(isPresented: $showServerSheet) {
                NavigationStack {
                    Form {
                        Section("Backend Server URL") {
                            TextField("http://127.0.0.1:8000", text: $draftURL)
                                #if os(iOS)
                                .keyboardType(.URL)
                                .textInputAutocapitalization(.never)
                                #endif
                                .autocorrectionDisabled()
                        }
                        Section {
                            Text("On Mac or iOS Simulator use http://127.0.0.1:8000. On a physical iPhone on the same Wi-Fi, enter your Mac's LAN URL (e.g. http://172.24.158.206:8000).")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                    }
                    .navigationTitle("Connection")
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button("Cancel") {
                                showServerSheet = false
                            }
                        }
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Connect") {
                                serverManager.updateServerURL(draftURL)
                                showServerSheet = false
                            }
                        }
                    }
                }
                #if os(macOS)
                .frame(minWidth: 420, minHeight: 220)
                #endif
            }
        }
        .task {
            await serverManager.ensureConnected()
        }
    }
}
