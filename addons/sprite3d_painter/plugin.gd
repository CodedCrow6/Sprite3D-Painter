@tool
extends EditorPlugin

const PainterPanel = preload("res://addons/sprite3d_painter/painter_panel.gd")

var _panel: Control
var _selection: EditorSelection


func _enter_tree() -> void:
	_panel = PainterPanel.new()
	_panel.name = "Sprite3D Painter"
	add_control_to_dock(DOCK_SLOT_RIGHT_BL, _panel)

	_selection = get_editor_interface().get_selection()
	_selection.selection_changed.connect(_on_selection_changed)


func _exit_tree() -> void:
	if _selection.selection_changed.is_connected(_on_selection_changed):
		_selection.selection_changed.disconnect(_on_selection_changed)
	remove_control_from_docks(_panel)
	_panel.queue_free()


func _on_selection_changed() -> void:
	var nodes := _selection.get_selected_nodes()
	var found: Sprite3D = null
	for node in nodes:
		if node is Sprite3D:
			found = node
			break
	_panel.set_sprite(found)
