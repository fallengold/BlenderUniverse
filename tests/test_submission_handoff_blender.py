"""Run the actual Provider submission-save script in a real Blender process."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest

from blender_universe.contracts.models import load_runtime_config
from blender_universe.providers.blender_environment import BlenderEnvironment

BLENDER = os.environ.get("BLENDER_EXECUTABLE") or shutil.which("blender")
pytestmark = pytest.mark.skipif(
    os.environ.get("BLENDER_INTEGRATION") != "1" or not BLENDER,
    reason="set BLENDER_INTEGRATION=1 and BLENDER_EXECUTABLE to run Blender integration",
)


def test_provider_submission_saves_builtin_font_without_rewriting_its_path(
    runtime_config_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    environment = BlenderEnvironment(
        runtime=load_runtime_config(runtime_config_path),
        workspace=tmp_path,
        environment_id="submission-font-test",
    )
    monkeypatch.setattr(environment, "check_alive", lambda: None)
    environment._connection = {"service_url": "http://runtime.test"}
    script = []

    class Client:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, *, json):
            script.append(json["code"])
            return httpx.Response(200, json={"executed": True}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "Client", Client)
    target = tmp_path / "output/submission.blend"
    target.parent.mkdir()
    environment._execute_submission_script("save", target)
    setup = (
        "import bpy\n"
        'curve = bpy.data.curves.new("Text", "FONT")\n'
        'obj = bpy.data.objects.new("Text", curve)\n'
        "bpy.context.scene.collection.objects.link(obj)\n"
        'assert curve.font.filepath == "<builtin>"\n'
    )
    path = tmp_path / "save.py"
    path.write_text(setup + script[0] + '\nassert curve.font.filepath == "<builtin>"\n')
    result = subprocess.run(
        [
            str(BLENDER),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert target.stat().st_size > 0


@pytest.mark.parametrize(
    "restore_success",
    [None, False, True],
    ids=["ordinary-save", "failed-code", "isolated-observation"],
)
def test_rollback_submission_reopens_without_checkpoint_resources(
    runtime_config_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    restore_success: bool | None,
) -> None:
    import json

    harness = (
        Path(__file__).resolve().parents[1]
        / "externals/blender-driver/src/blender_driver/blender_runtime.py"
    )
    work = tmp_path / "work"
    checkpoint = tmp_path / "checkpoints"
    work.mkdir()
    checkpoint.mkdir()
    assets = work / "assets"
    assets.mkdir()
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if not Path(font).exists():
        pytest.skip("external-font roundtrip requires DejaVuSans.ttf")
    shutil.copy2(font, assets / "font.ttf")
    # The library and main scene deliberately use different pixels at the same relative name.
    library_script = tmp_path / "library.py"
    library_script.write_text(f"""
import bpy
from pathlib import Path
root = Path({str(assets)!r})
image = bpy.data.images.new('LibraryTexture', width=2, height=2)
image.pixels[:] = [0, 1, 0, 1] * 4
image.filepath_raw = str(root / 'texture.png')
image.file_format = 'PNG'
image.save()
image.filepath = '//texture.png'
image.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=str(root / 'library.blend'), check_existing=False)
""")
    command = [str(BLENDER), "--background", "--factory-startup", "--python-exit-code", "1"]
    result = subprocess.run(
        command + ["--python", str(library_script)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr

    environment = BlenderEnvironment(
        runtime=load_runtime_config(runtime_config_path), workspace=work, environment_id="roundtrip"
    )
    monkeypatch.setattr(environment, "check_alive", lambda: None)
    environment._connection = {"service_url": "http://runtime.test"}
    saved_script = []

    class Client:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, *, json):
            saved_script.append(json["code"])
            return httpx.Response(200, json={"executed": True}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "Client", Client)
    output = work / "output/submission.blend"
    output.parent.mkdir()
    environment._execute_submission_script("save", output)
    producer = tmp_path / "producer.py"
    producer.write_text(f"""
import bpy, os, sys, importlib.util
from pathlib import Path
root = Path({str(work)!r})
checkpoint = Path({str(checkpoint)!r})
os.environ['BLENDER_DRIVER_BRIDGE_PORT'] = '12345'
os.environ['BLENDER_DRIVER_WORKSPACE'] = str(root)
spec = importlib.util.spec_from_file_location('roundtrip_runtime', {str(harness)!r})
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
bpy.ops.wm.save_as_mainfile(filepath=str(root / 'source.blend'), check_existing=False)
image = bpy.data.images.new('MainTexture', width=2, height=2)
image.pixels[:] = [1, 0, 0, 1] * 4
image.filepath_raw = str(root / 'texture.png')
image.file_format = 'PNG'
image.save()
image.filepath = '//texture.png'
image.use_fake_user = True
curve = bpy.data.curves.new('BuiltinText', 'FONT')
curve.body = 'Builtin stays builtin'
bpy.context.scene.collection.objects.link(bpy.data.objects.new('BuiltinText', curve))
external = bpy.data.curves.new('ExternalText', 'FONT')
external.font = bpy.data.fonts.load(str(root / 'assets/font.ttf'))
bpy.data.file_path_foreach(
    lambda owner, path, metadata: '//assets/font.ttf' if owner == external.font else None
)
bpy.context.scene.collection.objects.link(bpy.data.objects.new('ExternalText', external))
with bpy.data.libraries.load(str(root / 'assets/library.blend'), link=True) as (source, target):
    target.images = ['LibraryTexture']
bpy.data.libraries[0].filepath = '//assets/library.blend'
material = bpy.data.materials.new('LinkedMaterial')
material.use_nodes = True
node = material.node_tree.nodes.new('ShaderNodeTexImage')
node.image = bpy.data.images['LibraryTexture']
bpy.data.objects['Cube'].data.materials.append(material)
runtime = module.BlenderRuntime(code_error_recovery='document', checkpoint_dir=checkpoint)
# Prove restoration also undoes scene mutations, not only paths.
original = len(bpy.data.objects)
mutation = "bpy.data.objects.new('TransientMutation', None)"
error = {("" if restore_success else "; raise ValueError('rollback probe')")!r}
if {restore_success is not None!r}:
    result = runtime.execute_code(
        mutation + error, restore_after_execution={bool(restore_success)!r}
    )
    assert result['scene_effect'] == {("restored" if restore_success else "rolled_back")!r}, result
    assert len(bpy.data.objects) == original
    # A second rollback through the alternate slot must preserve resource identity.
    result = runtime.execute_code("raise ValueError('second rollback')")
    assert result['scene_effect'] == 'rolled_back', result
{saved_script[0]}
""")
    result = subprocess.run(
        command + ["--python", str(producer)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.stat().st_size > 0
    shutil.rmtree(checkpoint)
    findings = tmp_path / "reopened.json"
    inspect = tmp_path / "inspect.py"
    inspect.write_text(f"""
import bpy, json
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath={str(output)!r}, use_scripts=False)
main = bpy.data.images['MainTexture']
linked = bpy.data.images['LibraryTexture']
main.reload()
linked.reload()
assert main.pixels[0] > 0.9 and main.pixels[1] < 0.1
assert linked.pixels[0] < 0.1 and linked.pixels[1] > 0.9
assert linked.filepath == '//texture.png'
assert linked.library is not None
assert bpy.data.curves['BuiltinText'].font.filepath == '<builtin>'
external = bpy.data.curves['ExternalText'].font
assert Path(bpy.path.abspath(external.filepath)).is_file()
expected_library = Path({str(assets / "library.blend")!r})
assert Path(bpy.path.abspath(linked.library.filepath)).resolve() == expected_library
assert Path(bpy.path.abspath(main.filepath)).resolve() == Path({str(work / "texture.png")!r})
Path({str(findings)!r}).write_text(json.dumps({{'main_pixels':list(main.pixels[:4]),'linked_pixels':list(linked.pixels[:4]),'external_font':external.filepath,'library':linked.library.filepath}}))
""")
    result = subprocess.run(
        command + ["--python", str(inspect)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(findings.read_text())["main_pixels"][0] > 0.9
