# Blendkit Asset Retrieval

This context gives an agent bounded access to Blendkit search and download
without owning Blender, scene mutation, or a consuming runtime.

## Language

**Asset Candidate**:
An immutable snapshot of one catalog result that may be selected for download.
Its provider metadata is declared information, not verified asset quality.
_Avoid_: Search result, asset

**Candidate Reference**:
A short-lived opaque identifier for one Asset Candidate held by the service.
It carries no remote URL or credential.
_Avoid_: Asset URL, download URL

**Selection Snapshot**:
The bounded catalog facts retained internally for one Asset Candidate at a
specific time. It is audit evidence, is not returned in full to the model, and
is not the identity of downloaded content.
_Avoid_: Raw provider record, asset identity

**Candidate Card**:
The minimal model-facing projection used only to decide whether to inspect a
candidate preview. It contains the opaque Candidate Reference, semantic name,
scale and complexity signals, approximate transfer size, and sparse positive
risks. It excludes policy, license, and internal provenance.
_Avoid_: Selection Snapshot, provenance record

**Asset Preview**:
A bounded provider catalog image associated with an Asset Candidate for visual
selection. It is not derived from downloaded bytes and proves no asset parity.
_Avoid_: Thumbnail URL, validation render

**Download Root**:
The service-configured directory beneath which all downloaded packages are
published. A model cannot change it.
_Avoid_: Output path, Workspace

**Download Task**:
An asynchronous attempt to turn one Candidate Reference into a Downloaded Asset
Package. It may be inspected or cancelled through the download operation.
_Avoid_: Job, Blender download

**Output Name**:
An optional safe basename chosen for a Downloaded Asset Package and its payload.
It never contains a directory path and never authorizes overwrite.
_Avoid_: Destination, output path

**Downloaded Asset Package**:
A published directory containing one provider asset payload and its
Asset Manifest, plus an Asset Preview when preview policy requires one. It does
not claim Blender readability or imported quality and is the only persistent
product of this context.
_Avoid_: Download, imported asset

**Download Identity**:
The provider asset base ID and version ID. Mutable catalog facts are not part
of it.
_Avoid_: Selection Snapshot, package name

**Asset Manifest**:
The provenance record stored beside a downloaded payload, including provider
identity, asset version, author, license, byte size, download time, and the
package-relative payload path. It is the audit surface for information
deliberately omitted from agent-facing Provider responses.
_Avoid_: Metadata file, license file

**Provider Credential**:
Authentication material owned by the service operator and never exposed to the
agent. It may be absent for anonymous use or contain one owner-provisioned
access/refresh token bundle for authenticated retrieval.
_Avoid_: API key argument, token
