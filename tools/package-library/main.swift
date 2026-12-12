import SwiftUI
import UniformTypeIdentifiers

enum CameraState: String, CaseIterable, Identifiable {
    case unsure = "Not sure"
    case stock = "Stock"
    case r5 = "r5"
    case r6 = "r6"
    case r7 = "r7"
    var id: Self { self }

    var advice: String {
        switch self {
        case .unsure: "The Sony 4.04 version number cannot distinguish stock from the project revisions. Choose according to the module actually installed."
        case .stock: "All three ZIPs contain only the Creative Look module; there is no matching first-install package for stock 4.04."
        case .r5: "r6 uses a matching r5 as its update baseline; the verified baseline for r7 is r6."
        case .r6: "r7 uses a matching r6 as its update baseline, and also depends on the in-camera loader, the menu resources and the camera body color tables."
        case .r7: "r7 is the latest revision in this library; if it is already installed there is no need to update again."
        }
    }
}

struct ArchiveDocument: FileDocument {
    static let readableContentTypes: [UTType] = [.zip]
    let data: Data

    init(data: Data) { self.data = data }

    init(configuration: ReadConfiguration) throws {
        guard let data = configuration.file.regularFileContents else {
            throw CocoaError(.fileReadCorruptFile)
        }
        self.data = data
    }

    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        FileWrapper(regularFileWithContents: data)
    }
}

@MainActor
final class LibraryModel: ObservableObject {
    let archives = Dictionary(uniqueKeysWithValues: Revision.allCases.compactMap { revision in
        revision.verifiedArchive().map { (revision, $0) }
    })
    @Published var cameraState = CameraState.unsure
    @Published var isPicking = false
    @Published var isExporting = false
    @Published var isChecking = false
    @Published var results: [CheckResult] = []
    @Published var message: String?
    var exportName = ""
    var exportDocument: ArchiveDocument?
}

struct LibraryView: View {
    @StateObject private var model = LibraryModel()

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            VStack(alignment: .leading, spacing: 4) {
                Text("A7M3 · Release package tool")
                    .font(.system(size: 28, weight: .semibold))
                Text("ILCE-7M3 / Sony 4.04   ·   v0.01 Creative Look experimental edition")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
            }
            archiveLibrary
            cameraCompatibility
            batchCheck
            if let message = model.message {
                Text(message)
                    .font(.callout)
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
            }
            Text("Offline tool; it only verifies and exports files. It does not connect to or write to the camera.")
                .font(.footnote)
                .foregroundStyle(.secondary)
        }
        .padding(24)
        .frame(width: 680, alignment: .topLeading)
        .fileImporter(isPresented: $model.isPicking, allowedContentTypes: [.item], allowsMultipleSelection: true) { selection in
            switch selection {
            case .success(let urls): verify(urls)
            case .failure: model.message = "Cannot open the selected file."
            }
        }
        .fileExporter(
            isPresented: $model.isExporting, document: model.exportDocument,
            contentType: .zip, defaultFilename: model.exportName
        ) { result in
            switch result {
            case .success(let url): model.message = "Exported \(url.lastPathComponent)"
            case .failure: model.message = "Could not export the ZIP; check the destination directory."
            }
        }
    }

    private var archiveLibrary: some View {
        GroupBox {
            VStack(alignment: .leading, spacing: 8) {
                ForEach(Revision.allCases) { revision in
                    if revision != Revision.allCases.first { Divider() }
                    HStack(spacing: 10) {
                        Text(revision.rawValue.uppercased())
                            .font(.callout.monospaced().weight(.semibold))
                            .foregroundStyle(revision == .r7 ? Color.accentColor : Color.secondary)
                            .frame(width: 28, alignment: .leading)
                        VStack(alignment: .leading, spacing: 3) {
                            Text(revision.title).font(.body.weight(.medium))
                            Text(model.archives[revision] == nil ? "Missing or failed verification" : (revision == .r7 ? "Latest in library · SHA-256 matches" : "Historical version · SHA-256 matches"))
                                .font(.caption)
                                .foregroundStyle(model.archives[revision] == nil ? Color.orange : Color.secondary)
                        }
                        Spacer()
                        Button("Export ZIP…") { export(revision) }
                            .disabled(model.archives[revision] == nil)
                            .accessibilityLabel("Export \(revision.rawValue) ZIP")
                    }
                }
            }
            .padding(.vertical, 5)
        } label: {
            Label("Built-in release packages", systemImage: "archivebox")
        }
    }

    private var cameraCompatibility: some View {
        VStack(alignment: .leading, spacing: 7) {
            Picker("Version already in the camera body", selection: $model.cameraState) {
                ForEach(CameraState.allCases) { Text($0.rawValue).tag($0) }
            }
            .pickerStyle(.segmented)
            Text(model.cameraState.advice)
                .font(.callout)
                .fixedSize(horizontal: false, vertical: true)
        }
    }

    private var batchCheck: some View {
        GroupBox {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Text("Automatically identifies release ZIPs, a7fl.so and loader readbacks")
                        .font(.callout)
                        .foregroundStyle(.secondary)
                    Spacer()
                    if !model.results.isEmpty {
                        Button("Clear") { model.results.removeAll() }
                            .disabled(model.isChecking)
                    }
                    Button("Add files…") { model.isPicking = true }
                        .disabled(model.isChecking)
                }
                if model.isChecking {
                    ProgressView("Verifying…").controlSize(.small)
                } else if !model.results.isEmpty {
                    Text("Identified \(model.results.filter { $0.status.matched }.count) / \(model.results.count) files")
                        .font(.caption)
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 5) {
                            ForEach(model.results.indices, id: \.self) { index in
                                resultRow(model.results[index])
                            }
                        }
                    }
                    .frame(height: min(CGFloat(model.results.count) * 24, 128))
                }
            }
            .padding(.vertical, 5)
        } label: {
            Label("Batch-check existing files", systemImage: "doc.text.magnifyingglass")
        }
    }

    private func resultRow(_ result: CheckResult) -> some View {
        HStack {
            Text(result.filename)
                .lineLimit(1)
                .truncationMode(.middle)
                .textSelection(.enabled)
            Spacer()
            Label(result.status.label, systemImage: result.status.matched ? "checkmark.circle.fill" : "exclamationmark.circle")
                .foregroundStyle(result.status.matched ? Color.primary : Color.orange)
        }
        .font(.callout)
    }

    private func export(_ revision: Revision) {
        guard let archive = model.archives[revision] else { return }
        model.message = nil
        model.exportName = revision.exportName
        model.exportDocument = ArchiveDocument(data: archive)
        model.isExporting = true
    }

    private func verify(_ urls: [URL]) {
        guard !urls.isEmpty else { return }
        model.isChecking = true
        model.message = nil
        Task {
            let results = await Task.detached(priority: .userInitiated) {
                urls.map { url in
                    let scoped = url.startAccessingSecurityScopedResource()
                    defer { if scoped { url.stopAccessingSecurityScopedResource() } }
                    return Verifier.check(url)
                }
            }.value
            model.results.append(contentsOf: results)
            model.isChecking = false
        }
    }
}

struct LibraryApp: App {
    var body: some Scene {
        Window("A7M3 Developer Tools", id: "library") {
            TabView {
                LibraryView().tabItem { Label("Release packages", systemImage: "archivebox") }
                SimulatorView().tabItem { Label("QEMU simulation", systemImage: "display") }
            }
            .frame(minHeight: 460)
        }
            .windowResizability(.contentSize)
    }
}

let args = CommandLine.arguments.dropFirst()
if args.first == "--catalog" {
    var allMatch = true
    for revision in Revision.allCases {
        let valid = revision.verifiedArchive() != nil
        print("\(revision.rawValue): \(valid ? revision.zip.hash : "missing-or-invalid")")
        allMatch = allMatch && valid
    }
    exit(allMatch ? 0 : 1)
}
if args.count == 3, args.first == "--check",
   let mode = args.dropFirst().first, let path = args.last,
   mode == "auto" || FileKind(rawValue: mode) != nil {
    let result = Verifier.check(URL(fileURLWithPath: path), as: FileKind(rawValue: mode))
    print(result.status.rawValue)
    if let hash = result.hash { print(hash) }
    exit(result.status.matched ? 0 : 1)
}
LibraryApp.main()
