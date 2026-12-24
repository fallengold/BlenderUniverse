# Action-Turn Atoms

An atom is a batch whose inputs have one postcondition and do not need an
intermediate screenshot. The server still records each input separately.

## Usually Safe To Combine

- Focus or move into one stable editor, invoke one shortcut, enter a known
  numeric value or short text, confirm, and wait briefly.
- Select one visible object and perform one transform whose target and axes are
  already known.
- Hold and release modifiers around one shortcut in the same batch.
- Execute a short, deterministic navigation sequence inside an already observed
  popup.

Examples include rename, one numeric transform, one viewport orbit drag, and one
confirmed operator-search invocation.

## Split Into Separate Turns

- Opening a menu, submenu, popover, editor switch, file browser, render result,
  or any secondary window.
- Selecting an object when the next operation depends on exact identity.
- Changing Object/Edit/Sculpt/Texture Paint mode before mode-specific input.
- Rendering, compiling a material, voxel remeshing, sculpting, or any operation
  with variable completion time.
- Any click whose coordinate comes from pixels produced by an earlier input in
  the same proposed batch.
- Destructive edit plus cleanup, or mutation plus undo.

## Bounds

The live contract currently caps one batch at 128 actions, 30 seconds of
explicit waits, and a 45-second execution deadline. These are maximums, not
targets. Smaller semantic turns produce denser evidence and localize recovery.
