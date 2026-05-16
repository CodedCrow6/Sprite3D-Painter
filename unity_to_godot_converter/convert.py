"""
Unity to Godot C# Script Converter

A partial translator that converts Unity C# scripts into Godot C# skeleton code.
This module provides the core conversion logic using regex-based pattern matching.
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class ConversionResult:
    """Represents the result of a conversion operation."""
    success: bool
    output: str
    warnings: List[str]
    todos: List[str]


class UnityToGodotConverter:
    """
    Converts Unity C# scripts to Godot C# skeleton code.
    
    This converter uses regex-based pattern matching to:
    1. Replace class inheritance (MonoBehaviour → Node)
    2. Convert lifecycle methods (Update → _Process, Start → _Ready)
    3. Map common Unity APIs to Godot equivalents
    4. Insert TODO comments for complex conversions
    
    Strategy: Preserve original code in comments when replacement would break syntax.
    """
    
    # Class inheritance mappings
    CLASS_MAPPINGS = {
        r'\bMonoBehaviour\b': 'Node',
        r'\bScriptableObject\b': 'Resource',
        r'\bBehaviour\b': 'Node',
    }
    
    # Method signature mappings (Unity → Godot)
    METHOD_MAPPINGS = {
        # Lifecycle methods
        r'void\s+Start\s*\(\s*\)': 'public override void _Ready()',
        r'void\s+Update\s*\(\s*\)': 'public override void _Process(double delta)',
        r'void\s+FixedUpdate\s*\(\s*\)': 'public override void _PhysicsProcess(double delta)',
        r'void\s+OnDestroy\s*\(\s*\)': 'public override void _ExitTree()',
        r'void\s+OnEnable\s*\(\s*\)': 'public override void _EnterTree()',
        r'void\s+OnDisable\s*\(\s*\)': '// TODO: Implement OnDisable equivalent',
        
        # Input methods
        r'void\s+OnMouseDown\s*\(\s*\)': '// TODO: Use Godot input events (_Input, _GuiInput)',
        r'void\s+OnMouseUp\s*\(\s*\)': '// TODO: Use Godot input events',
    }
    
    # Property and field mappings
    PROPERTY_MAPPINGS = {
        r'\btransform\b': 'Transform',
        r'\bgameObject\b': 'this',
        r'\bname\b': 'Name',
        r'\btag\b': '// TODO: Use groups or custom property for tag',
        r'\blayer\b': 'Layer',
        r'\bactiveSelf\b': 'Visible',  # Approximation
        r'\bactiveInHierarchy\b': 'Visible',  # Approximation
    }
    
    # Static class method mappings
    STATIC_MAPPINGS = {
        r'Time\.deltaTime': '(float)delta',
        r'Time\.fixedDeltaTime': '(float)delta',  # Will need physics delta
        r'Time\.time': '(float)Time.Elapsed',
        r'Debug\.Log\s*\(': 'GD.Print(',
        r'Debug\.LogWarning\s*\(': 'GD.PrintWarn(',
        r'Debug\.LogError\s*\(': 'GD.PrintErr(',
        r'Debug\.DrawRay\s*': '// TODO: Use DebugDraw or remove',
        r'Application\.quit\s*\(\s*\)': 'GetTree().Quit()',
        r'SceneManager\.': '// TODO: Use Godot scene management',
    }
    
    # Component access patterns that need manual conversion
    COMPONENT_PATTERNS = [
        (r'GetComponent\s*<\s*(\w+)\s*>', 'GetNode<\\1>()'),
        (r'GetComponentInChildren\s*<\s*(\w+)\s*>', '/* TODO: Replace GetComponentInChildren with GetNode() */'),
        (r'GetComponentInParent\s*<\s*(\w+)\s*>', '/* TODO: Replace GetComponentInParent with GetNode() */'),
        (r'FindObjectOfType\s*<\s*(\w+)\s*>', '/* TODO: Replace FindObjectOfType with GetTree().GetNodesInGroup() */'),
        (r'FindObjectsOfType\s*<\s*(\w+)\s*>', '/* TODO: Replace FindObjectsOfType with GetTree().GetNodesInGroup() */'),
        (r'Instantiate\s*\(', '/* TODO: Replace Instantiate with .Duplicate() and AddChild() */'),
        (r'Destroy\s*\(', '/* TODO: Replace Destroy with queue_free() */'),
        (r'DestroyImmediate\s*\(', '/* TODO: Replace DestroyImmediate with queue_free() */'),
    ]
    
    # Input system mappings
    INPUT_PATTERNS = [
        (r'Input\.GetKey\s*\(\s*"([^"]+)"\s*\)', '/* TODO: Replace Input.GetKey with Input.IsKeyPressed(Key.*) */'),
        (r'Input\.GetKeyDown\s*\(\s*"([^"]+)"\s*\)', '/* TODO: Replace Input.GetKeyDown with input event */'),
        (r'Input\.GetKeyUp\s*\(\s*"([^"]+)"\s*\)', '/* TODO: Replace Input.GetKeyUp with input event */'),
        (r'Input\.GetAxis\s*\(\s*"([^"]+)"\s*\)', '/* TODO: Replace Input.GetAxis with InputMap actions */'),
        (r'Input\.GetButton\s*\(\s*"([^"]+)"\s*\)', '/* TODO: Replace Input.GetButton with Input.IsActionPressed() */'),
        (r'Input\.GetMouseButton\s*\(\s*(\d+)\s*\)', '/* TODO: Replace with Input.IsMouseButtonPressed() */'),
        (r'Input\.GetButtonDown\s*\(\s*"([^"]+)"\s*\)', '/* TODO: Replace Input.GetButtonDown with Input.IsActionJustPressed() */'),
    ]
    
    # Physics-related patterns
    PHYSICS_PATTERNS = [
        (r'\bRigidbody\b', '/* TODO: Replace Rigidbody with RigidBody3D or CharacterBody3D */'),
        (r'\bRigidbody2D\b', '/* TODO: Replace Rigidbody2D with RigidBody2D or CharacterBody2D */'),
        (r'\bCollider\b', '/* TODO: Replace Collider with CollisionShape3D */'),
        (r'\bCollider2D\b', '/* TODO: Replace Collider2D with CollisionShape2D */'),
        (r'\.velocity\b', '.LinearVelocity'),
        (r'\.angularVelocity\b', '.AngularVelocity'),
        (r'\.AddForce\s*\(', '.ApplyCentralImpulse('),
        (r'\.AddTorque\s*\(', '.ApplyTorqueImpulse('),
    ]
    
    # Animation patterns
    ANIMATION_PATTERNS = [
        (r'\bAnimator\b', '/* TODO: Replace Animator with AnimationTree */'),
        (r'\.SetBool\s*\(', '/* TODO: Use AnimationTree parameters - originally .SetBool( */'),
        (r'\.SetFloat\s*\(', '/* TODO: Use AnimationTree parameters - originally .SetFloat( */'),
        (r'\.SetInteger\s*\(', '/* TODO: Use AnimationTree parameters - originally .SetInteger( */'),
        (r'\.SetTrigger\s*\(', '/* TODO: Use AnimationTree parameters - originally .SetTrigger( */'),
        (r'\.Play\s*\(', '/* TODO: Use AnimationPlayer.Play() - originally .Play( */'),
    ]
    
    def __init__(self):
        self.warnings: List[str] = []
        self.todos: List[str] = []
        self.uses_3d_transforms = False
        self.uses_physics = False
    
    def convert(self, source_code: str) -> ConversionResult:
        """
        Convert Unity C# source code to Godot C# skeleton.
        
        Args:
            source_code: The Unity C# source code to convert
            
        Returns:
            ConversionResult with converted code, warnings, and TODOs
        """
        self.warnings = []
        self.todos = []
        self.uses_3d_transforms = False
        self.uses_physics = False
        
        result = source_code
        
        # First pass: detect usage patterns
        self._detect_usage_patterns(source_code)
        
        # Apply all conversions
        result = self._apply_class_mappings(result)
        result = self._apply_method_mappings(result)
        result = self._apply_property_mappings(result)
        result = self._apply_static_mappings(result)
        result = self._apply_component_patterns(result)
        result = self._apply_input_patterns(result)
        result = self._apply_physics_patterns(result)
        result = self._apply_animation_patterns(result)
        
        # Add Godot-specific imports and class modifiers
        result = self._add_godot_boilerplate(result)
        
        return ConversionResult(
            success=True,
            output=result,
            warnings=self.warnings,
            todos=self.todos
        )
    
    def _detect_usage_patterns(self, code: str) -> None:
        """Detect what Unity features are used in the code."""
        if re.search(r'\btransform\.', code):
            self.uses_3d_transforms = True
        
        physics_keywords = ['Rigidbody', 'Collider', 'Physics', 'velocity']
        if any(kw in code for kw in physics_keywords):
            self.uses_physics = True
    
    def _apply_class_mappings(self, code: str) -> str:
        """Replace Unity base classes with Godot equivalents."""
        result = code
        for pattern, replacement in self.CLASS_MAPPINGS.items():
            # Determine if we should use Node or Node3D
            if pattern == r'\bMonoBehaviour\b':
                if self.uses_3d_transforms or self.uses_physics:
                    replacement = 'Node3D'
                else:
                    replacement = 'Node'
            result = re.sub(pattern, replacement, result)
        return result
    
    def _apply_method_mappings(self, code: str) -> str:
        """Convert Unity lifecycle methods to Godot equivalents."""
        result = code
        for pattern, replacement in self.METHOD_MAPPINGS.items():
            if replacement.startswith('// TODO'):
                matches = re.finditer(pattern, result)
                for match in matches:
                    self.todos.append(f"Method conversion: {match.group()}")
            result = re.sub(pattern, replacement, result)
        return result
    
    def _apply_property_mappings(self, code: str) -> str:
        """Replace Unity properties with Godot equivalents."""
        result = code
        for pattern, replacement in self.PROPERTY_MAPPINGS.items():
            if replacement.startswith('// TODO'):
                matches = re.finditer(pattern, result)
                for match in matches:
                    self.todos.append(f"Property conversion: {match.group()}")
            result = re.sub(pattern, replacement, result)
        return result
    
    def _apply_static_mappings(self, code: str) -> str:
        """Replace Unity static class calls with Godot equivalents."""
        result = code
        for pattern, replacement in self.STATIC_MAPPINGS.items():
            if replacement.startswith('// TODO'):
                matches = re.finditer(pattern, result)
                for match in matches:
                    self.todos.append(f"Static method conversion: {match.group()}")
            result = re.sub(pattern, replacement, result)
        return result
    
    def _apply_component_patterns(self, code: str) -> str:
        """Handle component access patterns - preserve type info in comments."""
        result = code
        
        # Handle GetComponent with generic type - preserve the type
        getcomponent_pattern = r'GetComponent\s*<\s*(\w+)\s*>'
        matches = re.finditer(getcomponent_pattern, result)
        for match in matches:
            type_name = match.group(1)
            self.todos.append(f"Component access: GetComponent<{type_name}> → use GetNode<{type_name}>()")
        result = re.sub(getcomponent_pattern, r'GetNode<\1>()', result)
        
        # Handle other component patterns that need full replacement
        for pattern, replacement in self.COMPONENT_PATTERNS[1:]:  # Skip first (GetComponent)
            if 'TODO' in replacement:
                matches = re.findall(pattern, result)
                for match in matches:
                    if isinstance(match, tuple):
                        self.todos.append(f"Component: {match[0]} → needs manual conversion")
                    else:
                        self.todos.append(f"Component: {match} → needs manual conversion")
            result = re.sub(pattern, replacement, result)
        
        return result
    
    def _apply_input_patterns(self, code: str) -> str:
        """Convert Unity input calls to Godot equivalents - preserve context."""
        result = code
        
        for pattern, replacement in self.INPUT_PATTERNS:
            if 'TODO' in replacement:
                matches = re.finditer(pattern, result)
                for match in matches:
                    groups = match.groups()
                    if groups:
                        # Extract the input name/action
                        input_name = groups[0] if groups[0] else (groups[1] if len(groups) > 1 else "unknown")
                        self.todos.append(f"Input: {input_name} → configure in Godot InputMap")
                    else:
                        self.todos.append(f"Input method → use Godot Input system")
            result = re.sub(pattern, replacement, result)
        
        return result
    
    def _apply_physics_patterns(self, code: str) -> str:
        """Convert Unity physics calls to Godot equivalents."""
        result = code
        for pattern, replacement in self.PHYSICS_PATTERNS:
            if replacement.startswith('// TODO'):
                # Only flag if not already flagged
                matches = list(re.finditer(pattern, result))
                for match in matches:
                    # Avoid double-flagging (e.g., Rigidbody in field declaration vs type)
                    if not any(todo.find(match.group()) for todo in self.todos):
                        self.todos.append(f"Physics conversion: {match.group()}")
            result = re.sub(pattern, replacement, result)
        return result
    
    def _apply_animation_patterns(self, code: str) -> str:
        """Convert Unity animation calls to Godot equivalents."""
        result = code
        for pattern, replacement in self.ANIMATION_PATTERNS:
            if replacement.startswith('// TODO'):
                matches = list(re.finditer(pattern, result))
                for match in matches:
                    if not any(todo.find(match.group()) for todo in self.todos):
                        self.todos.append(f"Animation conversion: {match.group()}")
            result = re.sub(pattern, replacement, result)
        return result
    
    def _apply_smart_replacement(self, code: str, pattern: str, replacement: str, category: str) -> str:
        """
        Apply a regex replacement intelligently, avoiding broken substitutions.
        
        This method checks if the replacement would create invalid syntax before applying it.
        """
        # Check if this is a TODO replacement
        is_todo = replacement.startswith('// TODO')
        
        # Find all matches
        matches = list(re.finditer(pattern, code))
        
        if not matches:
            return code
        
        result = code
        
        for match in matches:
            match_start = match.start()
            match_end = match.end()
            
            # Get context around the match
            line_start = code.rfind('\n', 0, match_start) + 1
            line_end = code.find('\n', match_end)
            if line_end == -1:
                line_end = len(code)
            
            original_line = code[line_start:line_end]
            
            # Skip if this looks like it's in a comment or string
            if self._is_in_comment_or_string(code, match_start, match_end):
                continue
            
            # For TODO items, add a comment on the line before instead of breaking syntax
            if is_todo:
                # Just flag it for manual review, don't break the code
                self.todos.append(f"{category}: {match.group()} needs manual conversion")
            else:
                # Safe to apply replacement
                result = result[:match_start] + replacement + result[match_end:]
        
        return result
    
    def _is_in_comment_or_string(self, code: str, start: int, end: int) -> bool:
        """Check if a match is inside a comment or string literal."""
        # Simple heuristic: check if there's an odd number of quotes or // before the match
        preceding = code[:start]
        
        # Check for single-line comment
        last_newline = preceding.rfind('\n')
        line_before_match = preceding[last_newline+1:] if last_newline >= 0 else preceding
        if '//' in line_before_match:
            return True
        
        # Check for string (simplified - doesn't handle escaped quotes)
        quote_count = preceding.count('"') - preceding.count('\\"')
        if quote_count % 2 == 1:
            return True
        
        return False
    
    def _add_godot_boilerplate(self, code: str) -> str:
        """Add Godot-specific boilerplate code."""
        lines = code.split('\n')
        result_lines = []
        
        # Track if we've added the partial modifier
        added_partial = False
        
        for line in lines:
            # Add 'partial' keyword to class declarations
            if re.match(r'\s*(public\s+)?class\s+\w+', line) and not added_partial:
                # Check if 'partial' is already present
                if 'partial' not in line:
                    line = re.sub(
                        r'(public\s+)?class\s+(\w+)',
                        r'\1partial class \2',
                        line
                    )
                    added_partial = True
                
                # Add Godot namespace import if not present
                if 'using Godot;' not in code:
                    result_lines.insert(0, 'using Godot;')
                
                # Add System namespace if needed
                if 'using System;' not in code and 'Array' in code:
                    result_lines.insert(0 if len(result_lines) < 2 else 1, 'using System;')
            
            # Add export attribute hint for public fields
            if re.match(r'\s*public\s+\w+\s+\w+\s*;', line) or \
               re.match(r'\s*public\s+\w+\s+\w+\s*=', line):
                indent = len(line) - len(line.lstrip())
                result_lines.append(' ' * indent + '// [Export] Consider adding Export attribute for Godot editor')
            
            result_lines.append(line)
        
        return '\n'.join(result_lines)


def convert_file(input_path: str, output_path: str) -> ConversionResult:
    """
    Convert a Unity C# file to Godot C#.
    
    Args:
        input_path: Path to the input Unity C# file
        output_path: Path to write the converted Godot C# file
        
    Returns:
        ConversionResult with the conversion details
    """
    with open(input_path, 'r', encoding='utf-8') as f:
        source_code = f.read()
    
    converter = UnityToGodotConverter()
    result = converter.convert(source_code)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(result.output)
    
    return result


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) != 3:
        print("Usage: python convert.py <input_file.cs> <output_file.cs>")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    try:
        result = convert_file(input_file, output_file)
        
        print(f"✓ Conversion complete: {output_file}")
        
        if result.warnings:
            print(f"\n⚠ Warnings ({len(result.warnings)}):")
            for warning in result.warnings:
                print(f"  - {warning}")
        
        if result.todos:
            print(f"\n📋 TODOs ({len(result.todos)}):")
            for todo in result.todos[:10]:  # Show first 10
                print(f"  - {todo}")
            if len(result.todos) > 10:
                print(f"  ... and {len(result.todos) - 10} more")
        
    except FileNotFoundError as e:
        print(f"✗ Error: File not found - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)
