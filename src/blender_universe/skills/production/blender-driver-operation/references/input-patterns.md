# Input And Observation Patterns

## Coordinate Grounding

- Coordinates are top-left, unscaled, and valid only for the returned XID and
  dimensions. Rescreenshot after a window replacement or resize.
- A screenshot is agent grounding evidence, not a server-side cross-request
  frame token. The action endpoint samples its frame at batch start; content or
  same-size window state can change between requests. Inspect returned
  stale/partial/unknown metadata and after-frame rather than assuming optimistic
  concurrency.
- Move or click inside the intended editor before sending a context-sensitive
  Blender shortcut. The editor/region under the pointer participates in Blender
  shortcut resolution.
- Partially offscreen windows keep their full local dimensions; black padding is
  unavailable screen area, not a clickable desktop target. In an unmanaged or
  oversized Render Result, move the pointer over the visible Image Editor and
  zoom out incrementally until the complete image border is visible. Do not
  infer camera cropping from the physically clipped window alone.
- A closed Render Result can remain X11-viewable and uniform. The Driver may
  return and refocus another nonuniform same-PID Blender window. Trust the new
  `X-Window-Id` and re-ground coordinates.

## Reliable UI Paths

- Known operator: pointer in 3D Viewport, F3, type a sufficiently specific
  operator name, inspect results, then Enter only when the result is unique. If
  the after-frame does not contain that result pane and unique entry, do not
  continue with Enter or dependent transforms; cancel, re-ground the editor,
  and reopen search.
- Primitive-add search is mode-sensitive and may activate an interactive
  placement crosshair instead of immediately creating geometry. Verify Object
  Mode and the after-frame; cancel an unexpected placement modal with Escape
  before choosing a stable Add-menu or operator path.
- Rename selected object: F2, type text, Enter, short wait.
- Numeric transform: `G`/`R`/`S`, optional axis key, numeric text, Enter. Observe
  before chaining another transform if selection or mode is uncertain.
- Properties numeric fields: edit one field, commit it with Enter or a stable
  outside click, and inspect the displayed value before editing another field.
  An active text field can redirect later shortcuts, including render keys.
- Shader Editor setup: a node-editor shortcut or workspace change does not
  prove the lower area is editing the active object's material. Confirm the
  editor type, the `Object` shader context, the active object/material name,
  and the expected `New` button or material nodes before adding or connecting
  nodes. If a shortcut opens a texture or world context, cancel its popup and
  choose Shader Editor explicitly from the visible Editor Type menu.
- Shader socket drag: expose both endpoint sockets before dragging and inspect
  the resulting noodle before another connection. A wrong endpoint can open an
  insert-node search or replace an existing link; cancel the popup, reframe or
  separate overlapping nodes, and retry from newly observed coordinates.
- Open/close render: F12/F11 can create or replace an X11 frame. End the action
  turn and observe immediately. A render can outlive the action wait or initial
  outcome capture; an unavailable after-frame or blank in-progress Image Editor
  is not proof of zero delivery. Observe again after a bounded delay instead of
  repeating F12. Use the live action schema's maximum wait rather than guessing
  a longer unsupported delay.
- Modal/file browser recovery: use Escape as a single semantic turn, then
  observe. Do not click remembered main-window coordinates through a modal.
- Filtered Outliner selection: filtering does not change the active object.
  Type a distinctive name, select the visible row,
  then confirm identity in an independent visible surface such as the active
  object name or Properties context before a destructive or identity-sensitive
  edit. Outliner labels, disclosure arrows, restriction icons, and neighboring
  rows have different click targets; repeated unverified clicks are not proof
  that the intended object became active.

## Color Pickers

- Blender color-picker edits are not proven by text entry alone. When using the
  Hex field, enter a complete `#RRGGBBAA` value, then click a stable control
  outside the picker to commit it. Escape can revert the edit, and an active
  numeric field can redirect later shortcuts.
- Reopen the swatch or inspect the material in Material Preview after commit.
  For a final material claim, render and compare the visible surface roles; a
  renamed material and successful input batch do not prove the shader changed.

## Menus

Blender 5.2 popup letters can enter inline search instead of selecting mnemonic
submenus. Search text can be ambiguous across object families. Arrow keys,
ordinary digits, and Enter are more deterministic after the popup hierarchy is
known. A verified Add-menu path to the sixth Mesh entry was `Down`, `Right`,
`6`; this is evidence about that tested menu, not a universal ordinal contract.

Split action turns after opening a popup or submenu when item identity matters.
Visible mouse paths are preferable when labels and coordinates are clear.

## Key Vocabulary

Use `describe.key_vocabulary` as the authority. Named keys are not inferred from
Blender documentation, operating-system conventions, or another computer-use
API. Ordinary single-character keys and function keys are supported according
to the live contract. Unsupported values are rejected before input.
