## draw_canvas.gd
## An interactive Control that lets the user draw shapes and text.
## All commands are stored in an array so they can be replayed for
## rendering, undone individually, or exported to an ImageTexture.
@tool
extends Control

signal canvas_changed

# ── Tool enum ────────────────────────────────────────────────────────────────
enum Tool {
	FREEHAND,
	LINE,
	RECT,
	FILLED_RECT,
	ELLIPSE,
	FILLED_ELLIPSE,
	TEXT,
	ERASER,
}

# ── Public state (set by PainterPanel) ───────────────────────────────────────
var current_tool: Tool   = Tool.FREEHAND
var draw_color:   Color  = Color(0.1, 0.1, 0.8)   # blue-ish default
var bg_color:     Color  = Color(0.95, 0.95, 0.9)  # off-white background
var stroke_width: float  = 3.0
var font_size:    int    = 20
var canvas_size:  Vector2 = Vector2(512, 512)

# Grid overlay
var show_grid:    bool   = true
var grid_cells:   int    = 16          # number of cells across
var grid_color:   Color  = Color(0.6, 0.6, 0.6, 0.4)

# ── Internal state ────────────────────────────────────────────────────────────
var _commands: Array[Dictionary] = []  # committed draw commands
var _is_drawing: bool   = false
var _start_pos:  Vector2 = Vector2.ZERO
var _cur_pos:    Vector2 = Vector2.ZERO
var _freehand:   PackedVector2Array

# Pending text input (TEXT tool)
var _pending_text:     String  = ""
var _awaiting_text:    bool    = false
var _text_click_pos:   Vector2 = Vector2.ZERO


# ── Grid snapping helper ──────────────────────────────────────────────────────
func _snap_to_grid(pos: Vector2) -> Vector2:
	var step_x := canvas_size.x / float(grid_cells)
	var step_y := canvas_size.y / float(grid_cells)
	var snapped_x := round(pos.x / step_x) * step_x
	var snapped_y := round(pos.y / step_y) * step_y
	return Vector2(snapped_x, snapped_y)

# ── Lifecycle ─────────────────────────────────────────────────────────────────
func _ready() -> void:
	custom_minimum_size = canvas_size
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_CLICK


func _draw() -> void:
	# Background fill
	draw_rect(Rect2(Vector2.ZERO, canvas_size), bg_color)

	# Committed commands
	for cmd in _commands:
		_render_command(cmd)

	# Live preview while dragging
	if _is_drawing:
		_draw_preview()

	# Grid overlay (on top so it stays visible)
	if show_grid:
		_draw_grid()


# ── Input handling ────────────────────────────────────────────────────────────
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		_handle_mouse_button(event)
	elif event is InputEventMouseMotion and _is_drawing:
		if current_tool == Tool.LINE or current_tool == Tool.RECT or current_tool == Tool.FILLED_RECT:
			_cur_pos = _snap_to_grid(event.position)
		else:
			_cur_pos = event.position
		queue_redraw()


func _handle_mouse_button(event: InputEventMouseButton) -> void:
	if event.button_index != MOUSE_BUTTON_LEFT:
		return

	if event.pressed:
		_is_drawing = true
		_start_pos  = _snap_to_grid(event.position) if current_tool == Tool.LINE or current_tool == Tool.RECT or current_tool == Tool.FILLED_RECT else event.position
		_cur_pos    = _start_pos

		if current_tool == Tool.FREEHAND or current_tool == Tool.ERASER:
			_freehand = PackedVector2Array()
			_freehand.append(event.position)

		elif current_tool == Tool.TEXT:
			_is_drawing = false
			_text_click_pos = event.position
			_prompt_text()
			return
	else:
		if not _is_drawing:
			return
		_is_drawing = false
		_commit_stroke()
		queue_redraw()
		canvas_changed.emit()


func _input(event: InputEvent) -> void:
	# Capture keyboard when waiting for text input
	if _awaiting_text and event is InputEventKey and event.pressed:
		_handle_text_key(event)


func _handle_text_key(event: InputEventKey) -> void:
	if event.keycode == KEY_ENTER:
		_commit_text()
	elif event.keycode == KEY_ESCAPE:
		_awaiting_text = false
		_pending_text  = ""
	elif event.keycode == KEY_BACKSPACE:
		if _pending_text.length() > 0:
			_pending_text = _pending_text.left(_pending_text.length() - 1)
			queue_redraw()
	else:
		var ch := char(event.unicode)
		if ch.length() > 0 and event.unicode >= 32:
			_pending_text += ch
			queue_redraw()


# ── Drawing helpers ───────────────────────────────────────────────────────────
func _draw_preview() -> void:
	match current_tool:
		Tool.LINE:
			draw_line(_start_pos, _cur_pos, draw_color, stroke_width, true)

		Tool.FREEHAND:
			if _freehand.size() > 1:
				for i in range(_freehand.size() - 1):
					draw_line(_freehand[i], _freehand[i + 1],
							draw_color, stroke_width, true)
			if event_is_in_canvas(_cur_pos):
				_freehand.append(_cur_pos)

		Tool.ERASER:
			if _freehand.size() > 1:
				for i in range(_freehand.size() - 1):
					draw_line(_freehand[i], _freehand[i + 1],
							bg_color, stroke_width * 4.0, true)
			_freehand.append(_cur_pos)

		Tool.RECT:
			draw_rect(Rect2(_start_pos, _cur_pos - _start_pos),
					draw_color, false, stroke_width)

		Tool.FILLED_RECT:
			draw_rect(Rect2(_start_pos, _cur_pos - _start_pos), draw_color, true)

		Tool.ELLIPSE:
			_draw_ellipse_preview(_start_pos, _cur_pos, draw_color, false)

		Tool.FILLED_ELLIPSE:
			_draw_ellipse_preview(_start_pos, _cur_pos, draw_color, true)


func _draw_ellipse_preview(p1: Vector2, p2: Vector2,
		color: Color, filled: bool) -> void:
	var center := (p1 + p2) * 0.5
	var rx     = abs(p2.x - p1.x) * 0.5
	var ry     = abs(p2.y - p1.y) * 0.5
	# Approximate with a polygon
	var pts    := _make_ellipse_points(center, rx, ry, 64)
	if filled:
		draw_colored_polygon(pts, color)
	else:
		for i in range(pts.size()):
			var a := pts[i]
			var b := pts[(i + 1) % pts.size()]
			draw_line(a, b, color, stroke_width, true)


func _draw_grid() -> void:
	var step_x := canvas_size.x / float(grid_cells)
	var step_y := canvas_size.y / float(grid_cells)
	for i in range(1, grid_cells):
		var x := step_x * i
		var y := step_y * i
		draw_line(Vector2(x, 0), Vector2(x, canvas_size.y), grid_color, 1.0)
		draw_line(Vector2(0, y), Vector2(canvas_size.x, y), grid_color, 1.0)
	# Border
	draw_rect(Rect2(Vector2.ZERO, canvas_size), grid_color, false, 2.0)


func _render_command(cmd: Dictionary) -> void:
	match cmd.type:
		"line":
			draw_line(cmd.from, cmd.to, cmd.color, cmd.width, true)

		"freehand", "eraser":
			var pts: PackedVector2Array = cmd.points
			var c: Color = cmd.color
			var w: float = cmd.width
			if pts.size() > 1:
				for i in range(pts.size() - 1):
					draw_line(pts[i], pts[i + 1], c, w, true)

		"rect":
			draw_rect(cmd.rect, cmd.color, false, cmd.width)

		"filled_rect":
			draw_rect(cmd.rect, cmd.color, true)

		"ellipse":
			var pts := _make_ellipse_points(cmd.center, cmd.rx, cmd.ry, 64)
			for i in range(pts.size()):
				draw_line(pts[i], pts[(i + 1) % pts.size()],
						cmd.color, cmd.width, true)

		"filled_ellipse":
			var pts := _make_ellipse_points(cmd.center, cmd.rx, cmd.ry, 64)
			draw_colored_polygon(pts, cmd.color)

		"text":
			var font := ThemeDB.fallback_font
			draw_string(font, cmd.pos, cmd.text,
					HORIZONTAL_ALIGNMENT_LEFT, -1, cmd.size, cmd.color)


# ── Committing strokes ────────────────────────────────────────────────────────
func _commit_stroke() -> void:
	match current_tool:
		Tool.LINE:
			_commands.append({
				"type":  "line",
				"from":  _start_pos,
				"to":    _cur_pos,
				"color": draw_color,
				"width": stroke_width,
			})

		Tool.FREEHAND:
			if _freehand.size() > 1:
				_commands.append({
					"type":   "freehand",
					"points": _freehand.duplicate(),
					"color":  draw_color,
					"width":  stroke_width,
				})

		Tool.ERASER:
			if _freehand.size() > 1:
				_commands.append({
					"type":   "eraser",
					"points": _freehand.duplicate(),
					"color":  bg_color,
					"width":  stroke_width * 4.0,
				})

		Tool.RECT:
			_commands.append({
				"type":  "rect",
				"rect":  Rect2(_start_pos, _cur_pos - _start_pos),
				"color": draw_color,
				"width": stroke_width,
			})

		Tool.FILLED_RECT:
			_commands.append({
				"type":  "filled_rect",
				"rect":  Rect2(_start_pos, _cur_pos - _start_pos),
				"color": draw_color,
			})

		Tool.ELLIPSE:
			var center := (_start_pos + _cur_pos) * 0.5
			_commands.append({
				"type":   "ellipse",
				"center": center,
				"rx":     abs(_cur_pos.x - _start_pos.x) * 0.5,
				"ry":     abs(_cur_pos.y - _start_pos.y) * 0.5,
				"color":  draw_color,
				"width":  stroke_width,
			})

		Tool.FILLED_ELLIPSE:
			var center := (_start_pos + _cur_pos) * 0.5
			_commands.append({
				"type":   "filled_ellipse",
				"center": center,
				"rx":     abs(_cur_pos.x - _start_pos.x) * 0.5,
				"ry":     abs(_cur_pos.y - _start_pos.y) * 0.5,
				"color":  draw_color,
			})


func _prompt_text() -> void:
	_awaiting_text = true
	_pending_text  = ""
	# Visual cue handled in _draw via _awaiting_text flag
	grab_focus()
	queue_redraw()


func _commit_text() -> void:
	if _pending_text.strip_edges() == "":
		_awaiting_text = false
		return
	_commands.append({
		"type":  "text",
		"pos":   _text_click_pos,
		"text":  _pending_text,
		"color": draw_color,
		"size":  font_size,
	})
	_pending_text  = ""
	_awaiting_text = false
	canvas_changed.emit()
	queue_redraw()


# ── Geometry helpers ──────────────────────────────────────────────────────────
func _make_ellipse_points(center: Vector2, rx: float, ry: float,
		segments: int) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in range(segments):
		var angle := TAU * i / float(segments)
		pts.append(center + Vector2(cos(angle) * rx, sin(angle) * ry))
	return pts


func event_is_in_canvas(pos: Vector2) -> bool:
	return Rect2(Vector2.ZERO, canvas_size).has_point(pos)


# ── Public API ────────────────────────────────────────────────────────────────
func clear() -> void:
	_commands.clear()
	queue_redraw()
	canvas_changed.emit()


func undo() -> void:
	if _commands.size() > 0:
		_commands.pop_back()
		queue_redraw()
		canvas_changed.emit()


func resize_canvas(new_size: Vector2) -> void:
	canvas_size = new_size
	custom_minimum_size = new_size
	queue_redraw()


## Renders all commands into an Image via a temporary SubViewport.
## Caller must `await` this coroutine.
func capture_image() -> Image:
	# Build a temporary SubViewport to render the canvas
	var vp := SubViewport.new()
	vp.size = Vector2i(canvas_size)
	vp.transparent_bg = false
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE

	# Inner draw node replays commands using the same _render_command logic
	var draw_node := _CanvasRenderer.new()
	draw_node.commands = _commands.duplicate(true)
	draw_node.bg       = bg_color
	draw_node.size     = canvas_size
	vp.add_child(draw_node)

	add_child(vp)
	await RenderingServer.frame_post_draw

	var img := vp.get_texture().get_image()
	vp.queue_free()
	return img


## Load an existing Image onto the canvas as a background command.
func load_image(img: Image) -> void:
	var tex := ImageTexture.create_from_image(img)
	_commands.clear()
	_commands.append({"type": "texture", "texture": tex,
			"size": Vector2(img.get_width(), img.get_height())})
	queue_redraw()


# ── Inner renderer (used inside capture SubViewport) ─────────────────────────
class _CanvasRenderer extends Node2D:
	var commands: Array[Dictionary] = []
	var bg:   Color  = Color.WHITE
	var size: Vector2 = Vector2(512, 512)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), bg)
		for cmd in commands:
			_exec(cmd)

	func _exec(cmd: Dictionary) -> void:
		match cmd.type:
			"line":
				draw_line(cmd.from, cmd.to, cmd.color, cmd.width, true)

			"freehand", "eraser":
				var pts: PackedVector2Array = cmd.points
				if pts.size() > 1:
					for i in range(pts.size() - 1):
						draw_line(pts[i], pts[i + 1], cmd.color, cmd.width, true)

			"rect":
				draw_rect(cmd.rect, cmd.color, false, cmd.width)

			"filled_rect":
				draw_rect(cmd.rect, cmd.color, true)

			"ellipse":
				var pts := _ellipse_pts(cmd.center, cmd.rx, cmd.ry, 64)
				for i in range(pts.size()):
					draw_line(pts[i], pts[(i + 1) % pts.size()],
							cmd.color, cmd.width, true)

			"filled_ellipse":
				var pts := _ellipse_pts(cmd.center, cmd.rx, cmd.ry, 64)
				draw_colored_polygon(pts, cmd.color)

			"text":
				var font := ThemeDB.fallback_font
				draw_string(font, cmd.pos, cmd.text,
						HORIZONTAL_ALIGNMENT_LEFT, -1, cmd.size, cmd.color)

			"texture":
				draw_texture_rect(cmd.texture, Rect2(Vector2.ZERO, cmd.size), false)

	func _ellipse_pts(center: Vector2, rx: float, ry: float,
			segs: int) -> PackedVector2Array:
		var pts := PackedVector2Array()
		for i in range(segs):
			var a := TAU * i / float(segs)
			pts.append(center + Vector2(cos(a) * rx, sin(a) * ry))
		return pts
