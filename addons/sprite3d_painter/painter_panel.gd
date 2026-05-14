## painter_panel.gd
## The editor dock panel. Builds its entire UI in code (no .tscn needed).
## Manages the link between the DrawCanvas and the selected Sprite3D.
@tool
extends Control

const DrawCanvas = preload("res://addons/sprite3d_painter/draw_canvas.gd")

# ── State ─────────────────────────────────────────────────────────────────────
var _sprite: Sprite3D = null
var _canvas: DrawCanvas

# Toolbar widgets (kept as references so we can read / update them)
var _tool_buttons:  Array[Button] = []
var _color_picker:  ColorPickerButton
var _width_spin:    SpinBox
var _font_size_spin: SpinBox
var _grid_check:    CheckBox
var _grid_spin:     SpinBox
var _status_label:  Label
var _apply_btn:     Button
var _undo_btn:      Button
var _clear_btn:     Button
var _canvas_scroll: ScrollContainer

# Matching order with DrawCanvas.Tool enum
const TOOL_LABELS := [
	"✏ Free",
	"╱ Line",
	"▭ Rect",
	"▬ Fill Rect",
	"◯ Ellipse",
	"● Fill Ellipse",
	"T Text",
	"⌫ Eraser",
]

const TOOL_TIPS := [
	"Freehand draw",
	"Straight line",
	"Rectangle outline",
	"Filled rectangle",
	"Ellipse outline",
	"Filled ellipse",
	"Click then type, Enter to commit",
	"Erase (paints with background colour)",
]


# ── Build UI ──────────────────────────────────────────────────────────────────
func _ready() -> void:
	_build_ui()


func _build_ui() -> void:
	# Root layout
	var root := VBoxContainer.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(root)

	# ── Header bar ────────────────────────────────────────────────────────────
	var header := HBoxContainer.new()
	root.add_child(header)

	var title := Label.new()
	title.text = "🖊 Sprite3D Painter"
	title.add_theme_font_size_override("font_size", 14)
	header.add_child(title)

	_status_label = Label.new()
	_status_label.text = "  No Sprite3D selected"
	_status_label.add_theme_color_override("font_color", Color(0.6, 0.6, 0.6))
	_status_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(_status_label)

	root.add_child(HSeparator.new())

	# ── Texture controls ──────────────────────────────────────────────────────
	var tex_row := HBoxContainer.new()
	root.add_child(tex_row)

	var size_lbl := Label.new()
	size_lbl.text = "Canvas:"
	tex_row.add_child(size_lbl)

	var size_options := OptionButton.new()
	for s in ["256×256", "512×512", "1024×1024", "2048×2048"]:
		size_options.add_item(s)
	size_options.selected = 1  # 512 default
	size_options.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	size_options.item_selected.connect(_on_canvas_size_selected)
	tex_row.add_child(size_options)

	var load_btn := Button.new()
	load_btn.text = "Load from Sprite"
	load_btn.tooltip_text = "Copy the Sprite3D's current texture onto the canvas"
	load_btn.pressed.connect(_on_load_from_sprite)
	tex_row.add_child(load_btn)

	root.add_child(HSeparator.new())

	# ── Tool buttons ──────────────────────────────────────────────────────────
	var tool_grid := GridContainer.new()
	tool_grid.columns = 4
	root.add_child(tool_grid)

	for i in TOOL_LABELS.size():
		var btn := Button.new()
		btn.text = TOOL_LABELS[i]
		btn.tooltip_text = TOOL_TIPS[i]
		btn.toggle_mode = true
		btn.pressed.connect(_on_tool_selected.bind(i, btn))
		_tool_buttons.append(btn)
		tool_grid.add_child(btn)

	# Select freehand by default
	_tool_buttons[0].button_pressed = true

	root.add_child(HSeparator.new())

	# ── Style controls ────────────────────────────────────────────────────────
	var style_row1 := HBoxContainer.new()
	root.add_child(style_row1)

	style_row1.add_child(_make_label("Colour"))
	_color_picker = ColorPickerButton.new()
	_color_picker.color = Color(0.1, 0.1, 0.8)
	_color_picker.custom_minimum_size = Vector2(60, 0)
	_color_picker.color_changed.connect(_on_color_changed)
	style_row1.add_child(_color_picker)

	style_row1.add_child(_make_label("  Width"))
	_width_spin = SpinBox.new()
	_width_spin.min_value = 1
	_width_spin.max_value = 64
	_width_spin.value = 3
	_width_spin.suffix = "px"
	_width_spin.custom_minimum_size = Vector2(70, 0)
	_width_spin.value_changed.connect(_on_width_changed)
	style_row1.add_child(_width_spin)

	var style_row2 := HBoxContainer.new()
	root.add_child(style_row2)

	style_row2.add_child(_make_label("Font sz"))
	_font_size_spin = SpinBox.new()
	_font_size_spin.min_value = 8
	_font_size_spin.max_value = 128
	_font_size_spin.value = 20
	_font_size_spin.suffix = "pt"
	_font_size_spin.custom_minimum_size = Vector2(70, 0)
	_font_size_spin.value_changed.connect(_on_font_size_changed)
	style_row2.add_child(_font_size_spin)

	root.add_child(HSeparator.new())

	# ── Grid controls ─────────────────────────────────────────────────────────
	var grid_row := HBoxContainer.new()
	root.add_child(grid_row)

	_grid_check = CheckBox.new()
	_grid_check.text = "Grid"
	_grid_check.button_pressed = true
	_grid_check.toggled.connect(_on_grid_toggled)
	grid_row.add_child(_grid_check)

	grid_row.add_child(_make_label("  Cells"))
	_grid_spin = SpinBox.new()
	_grid_spin.min_value = 2
	_grid_spin.max_value = 64
	_grid_spin.value = 16
	_grid_spin.custom_minimum_size = Vector2(60, 0)
	_grid_spin.value_changed.connect(_on_grid_cells_changed)
	grid_row.add_child(_grid_spin)

	root.add_child(HSeparator.new())

	# ── Canvas (scrollable) ───────────────────────────────────────────────────
	_canvas_scroll = ScrollContainer.new()
	_canvas_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_canvas_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	root.add_child(_canvas_scroll)

	_canvas = DrawCanvas.new()
	_canvas_scroll.add_child(_canvas)
	_canvas.canvas_changed.connect(_on_canvas_changed)

	root.add_child(HSeparator.new())

	# ── Action buttons ────────────────────────────────────────────────────────
	var action_row := HBoxContainer.new()
	root.add_child(action_row)

	_undo_btn = Button.new()
	_undo_btn.text = "↩ Undo"
	_undo_btn.pressed.connect(_canvas.undo)
	action_row.add_child(_undo_btn)

	_clear_btn = Button.new()
	_clear_btn.text = "🗑 Clear"
	_clear_btn.pressed.connect(_on_clear_pressed)
	action_row.add_child(_clear_btn)

	action_row.add_child(_make_spacer())

	_apply_btn = Button.new()
	_apply_btn.text = "▶ Apply to Sprite3D"
	_apply_btn.disabled = true
	_apply_btn.pressed.connect(_on_apply_pressed)
	_apply_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_apply_btn.add_theme_color_override("font_color", Color(0.2, 0.8, 0.4))
	action_row.add_child(_apply_btn)

	# Help hint for TEXT tool
	var hint := Label.new()
	hint.text = "TEXT tool: click on canvas → type → Enter"
	hint.add_theme_font_size_override("font_size", 10)
	hint.add_theme_color_override("font_color", Color(0.5, 0.5, 0.5))
	root.add_child(hint)


# ── Utility ───────────────────────────────────────────────────────────────────
func _make_label(txt: String) -> Label:
	var l := Label.new()
	l.text = txt
	return l


func _make_spacer() -> Control:
	var s := Control.new()
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return s


# ── Public API ────────────────────────────────────────────────────────────────
func set_sprite(sprite: Sprite3D) -> void:
	_sprite = sprite
	if sprite:
		_status_label.text = "  " + sprite.name
		_status_label.add_theme_color_override("font_color", Color(0.3, 0.8, 0.3))
		_apply_btn.disabled = false
	else:
		_status_label.text = "  No Sprite3D selected"
		_status_label.add_theme_color_override("font_color", Color(0.6, 0.6, 0.6))
		_apply_btn.disabled = true


# ── Callbacks ─────────────────────────────────────────────────────────────────
func _on_tool_selected(index: int, pressed_btn: Button) -> void:
	# Un-press all other tool buttons
	for btn in _tool_buttons:
		btn.button_pressed = false
	pressed_btn.button_pressed = true
	_canvas.current_tool = index as DrawCanvas.Tool


func _on_color_changed(color: Color) -> void:
	_canvas.draw_color = color


func _on_width_changed(value: float) -> void:
	_canvas.stroke_width = value


func _on_font_size_changed(value: float) -> void:
	_canvas.font_size = int(value)


func _on_grid_toggled(enabled: bool) -> void:
	_canvas.show_grid = enabled
	_canvas.queue_redraw()


func _on_grid_cells_changed(value: float) -> void:
	_canvas.grid_cells = int(value)
	_canvas.queue_redraw()


func _on_canvas_size_selected(idx: int) -> void:
	var sizes := [256, 512, 1024, 2048]
	var s := float(sizes[idx])
	_canvas.resize_canvas(Vector2(s, s))


func _on_canvas_changed() -> void:
	pass  # Could show a "modified" indicator here


func _on_clear_pressed() -> void:
	_canvas.clear()


func _on_load_from_sprite() -> void:
	if not _sprite or not _sprite.texture:
		_status_label.text = "  Sprite has no texture!"
		return
	var img: Image = _sprite.texture.get_image()
	if img:
		_canvas.load_image(img)


func _on_apply_pressed() -> void:
	if not _sprite:
		return
	_apply_btn.text = "⏳ Rendering…"
	_apply_btn.disabled = true
	_do_apply.call_deferred()


func _do_apply() -> void:
	var img: Image = await _canvas.capture_image()
	if img:
		var tex := ImageTexture.create_from_image(img)
		_sprite.texture = tex

	_apply_btn.text = "▶ Apply to Sprite3D"
	_apply_btn.disabled = (_sprite == null)
