from __future__ import annotations

import json

from blender_universe.blendkit.metadata import build_selection_snapshot


def full_record() -> dict:
    return {
        "assetBaseId": "base",
        "id": "version",
        "versionNumber": 3,
        "assetType": "model",
        "displayName": "Detailed Chair",
        "description": "Provider supplied description",
        "descriptionHtml": "<script>ignore()</script>",
        "tags": ["chair", "wood"],
        "category": "furniture",
        "author": {
            "id": 7,
            "fullName": "Author",
            "aboutMe": "unbounded biography",
            "aboutMeUrl": "https://example.com/profile",
            "socialNetworks": [{"url": "https://example.com/social"}],
        },
        "license": "royalty_free",
        "isFree": True,
        "canDownload": True,
        "isPrivate": False,
        "access": "free",
        "sourceAppName": "blender",
        "sourceAppVersion": "4.2.0",
        "created": "2026-01-01T00:00:00Z",
        "lastBlendUpload": "2026-01-02T00:00:00Z",
        "verificationStatus": "validated",
        "score": 12.5,
        "ratingsAverage": {"quality": 8.5},
        "ratingsCount": {"quality": 10},
        "thumbnailMiddleUrl": "https://public.blenderkit.com/preview.jpg",
        "url": "https://www.blendkit.com/api/v1/assets/version/",
        "dictParameters": {
            "dimensionX": 1.0,
            "dimensionY": 2.0,
            "dimensionZ": 3.0,
            "faceCount": 100,
            "faceCountRender": 120,
            "objectCount": 2,
            "uv": True,
            "rig": False,
            "engines": ["[cycles]"],
            "materials": ["[Wood]"],
            "productLink": "https://example.com/product",
            "validatedManufacturerOutput": "untrusted generated prose",
        },
        "files": [
            {
                "fileType": "blend",
                "fileUploadSize": 1234,
                "downloadUrl": "https://www.blendkit.com/api/v1/downloads/1/",
            },
            {
                "fileType": "resolution_2K",
                "fileUploadSize": 1000,
                "downloadUrl": "https://www.blendkit.com/api/v1/downloads/2/",
            },
        ],
    }


def test_selection_snapshot_exposes_grouped_metadata_without_remote_capabilities() -> None:
    snapshot = build_selection_snapshot(full_record())
    serialized = json.dumps(snapshot)

    assert snapshot["identity"]["asset_version_id"] == "version"
    assert snapshot["declared_geometry"]["face_count_authored"] == 100
    assert snapshot["declared_geometry"]["face_count_render_estimate"] == 120
    assert snapshot["declared_materials"]["engines"] == ["cycles"]
    assert snapshot["provider_signals"]["quality_rating_count"] == 10
    assert snapshot["preview_descriptor"]["sources"]["full"]["source_field"]
    assert [item["file_type"] for item in snapshot["files_summary"]] == [
        "blend",
        "resolution_2K",
    ]
    for forbidden in (
        "downloadUrl",
        "descriptionHtml",
        "aboutMe",
        "socialNetworks",
        "productLink",
        "validatedManufacturerOutput",
        "https://",
    ):
        assert forbidden not in serialized


def test_selection_snapshot_excludes_hidden_provider_fields_and_remote_urls() -> None:
    first = full_record()
    second = full_record()
    second["descriptionHtml"] = "<p>changed hidden content</p>"
    assert build_selection_snapshot(first) == build_selection_snapshot(second)

    second["displayName"] = "Changed visible name"
    assert build_selection_snapshot(first) != build_selection_snapshot(second)

    third = full_record()
    third["thumbnailMiddleUrl"] = "https://public.blenderkit.com/updated-preview.jpg"
    assert "https://" not in json.dumps(build_selection_snapshot(third))

    fourth = full_record()
    fourth["thumbnailSmallUrl"] = "https://public.blenderkit.com/small.jpg"
    fifth = full_record()
    fifth["thumbnailSmallUrl"] = "https://public.blenderkit.com/updated-small.jpg"
    assert "https://" not in json.dumps(build_selection_snapshot(fourth))
    assert "https://" not in json.dumps(build_selection_snapshot(fifth))
