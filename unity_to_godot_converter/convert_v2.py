"""
Unity to Godot C# Script Converter v2

A smarter partial translator that converts Unity C# scripts into Godot C# skeleton code.
This version uses a line-by-line approach to preserve code structure while adding helpful comments.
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
    
    Strategy: Process line-by-line, add comments ABOVE problematic lines instead of breaking them.
    """
    
    def __init__(self):
        self.warnings: List[str] = []
        self.todos: List[str] = []
        self.uses_3d_transforms = False
        self.uses_physics = False
        self.uses_animation = False
    
    def convert(self, source_code: str) -> ConversionResult:
        """Convert Unity C# source code to Godot C# skeleton."""
        self.warnings = []
        self.todos = []
        self.uses_3d_transforms = False
        self.uses_physics = False
        self.uses_animation = False
        
        # First pass: detect usage patterns
        self._detect_usage_patterns(source_code)
        
        # Second pass: process line by line
        lines = source_code.split('\n')
        output_lines = []
        
        for i, line in enumerate(lines):
            # Check for patterns that need comments above
            comments_above = self._check_line_for_comments(line)
            
            # Add any comments needed
            for comment in comments_above:
                indent = len(line) - len(line.lstrip())
                output_lines.append(' ' * indent + f'// TODO: {comment}')
            
            # Apply safe replacements to the line itself
            converted_line = self._apply_safe_replacements(line)
            output_lines.append(converted_line)
        
        # Add Godot namespace if needed
        result = '\n'.join(output_lines)
        if 'using Godot;' not in result:
            result = 'using Godot;\n' + result
        
        # Remove UnityEngine if desired (optional)
        # result = re.sub(r'using\s+UnityEngine;\s*\n', '', result)
        
        return ConversionResult(
            success=True,
            output=result,
            warnings=self.warnings,
            todos=self.todos
        )
    
    def _detect_usage_patterns(self, code: str) -> None:
        """Detect what Unity features are used in the code."""
        if re.search(r'\btransform\b', code):
            self.uses_3d_transforms = True
        
        if re.search(r'\b(Rigidbody|Collider|Physics|velocity)\b', code):
            self.uses_physics = True
            
        if re.search(r'\b(Animator|Animation)\b', code):
            self.uses_animation = True
    
    def _check_line_for_comments(self, line: str) -> List[str]:
        """Check if a line needs TODO comments above it."""
        comments = []
        
        # Check for component types in field declarations
        if re.search(r'\bRigidbody\b', line):
            comments.append("Replace Rigidbody with RigidBody3D or CharacterBody3D")
        if re.search(r'\bRigidbody2D\b', line):
            comments.append("Replace Rigidbody2D with RigidBody2D or CharacterBody2D")
        if re.search(r'\bCollider\b', line) and 'Collider2D' not in line:
            comments.append("Replace Collider with CollisionShape3D")
        if re.search(r'\bCollider2D\b', line):
            comments.append("Replace Collider2D with CollisionShape2D")
        if re.search(r'\bAnimator\b', line):
            comments.append("Replace Animator with AnimationTree")
        
        # Check for method calls that need conversion
        if re.search(r'\.SetBool\s*\(', line):
            comments.append("Use AnimationTree parameters instead of SetBool")
        if re.search(r'\.SetFloat\s*\(', line):
            comments.append("Use AnimationTree parameters instead of SetFloat")
        if re.search(r'\.SetInteger\s*\(', line):
            comments.append("Use AnimationTree parameters instead of SetInteger")
        if re.search(r'\.SetTrigger\s*\(', line):
            comments.append("Use AnimationTree parameters instead of SetTrigger")
        
        if re.search(r'Instantiate\s*\(', line):
            comments.append("Replace Instantiate() with .Duplicate() and AddChild()")
        if re.search(r'\bDestroy\s*\(', line):
            comments.append("Replace Destroy() with queue_free()")
        if re.search(r'FindObjectOfType\s*<', line):
            comments.append("Replace FindObjectOfType with GetTree().GetNodesInGroup()")
        if re.search(r'GetComponentInChildren\s*<', line):
            comments.append("Replace GetComponentInChildren with GetNode() traversal")
        if re.search(r'GetComponentInParent\s*<', line):
            comments.append("Replace GetComponentInParent with GetNode() traversal")
        
        # Input system
        input_match = re.search(r'Input\.GetAxis\s*\(\s*"([^"]+)"\s*\)', line)
        if input_match:
            comments.append(f"Configure InputMap action '{input_match.group(1)}' in Project Settings")
        if re.search(r'Input\.GetKey\s*\(', line):
            comments.append("Replace Input.GetKey with Input.IsKeyPressed(Key.*)")
        if re.search(r'Input\.GetButtonDown\s*\(', line):
            comments.append("Replace Input.GetButtonDown with Input.IsActionJustPressed()")
        if re.search(r'Input\.GetButton\s*\(', line):
            comments.append("Replace Input.GetButton with Input.IsActionPressed()")
        
        # Scene management
        if re.search(r'SceneManager\.', line):
            comments.append("Use Godot scene management (GetTree().ChangeSceneTo...)")
        
        return comments
    
    def _apply_safe_replacements(self, line: str) -> str:
        """Apply replacements that won't break code structure."""
        result = line
        
        # Class inheritance
        if re.search(r':\s*MonoBehaviour\b', result):
            if self.uses_3d_transforms or self.uses_physics:
                result = re.sub(r':\s*MonoBehaviour\b', ': Node3D', result)
            else:
                result = re.sub(r':\s*MonoBehaviour\b', ': Node', result)
        
        if re.search(r':\s*ScriptableObject\b', result):
            result = re.sub(r':\s*ScriptableObject\b', ': Resource', result)
        
        # Lifecycle methods
        result = re.sub(r'void\s+Start\s*\(\s*\)', 'public override void _Ready()', result)
        result = re.sub(r'void\s+Update\s*\(\s*\)', 'public override void _Process(double delta)', result)
        result = re.sub(r'void\s+FixedUpdate\s*\(\s*\)', 'public override void _PhysicsProcess(double delta)', result)
        result = re.sub(r'void\s+OnDestroy\s*\(\s*\)', 'public override void _ExitTree()', result)
        result = re.sub(r'void\s+OnEnable\s*\(\s*\)', 'public override void _EnterTree()', result)
        
        # Properties
        result = re.sub(r'\btransform\b', 'Transform', result)
        result = re.sub(r'\bgameObject\b', 'this', result)
        result = re.sub(r'\bname\b(?!\s*=)', 'Name', result)  # Avoid matching variable names
        
        # Static calls
        result = re.sub(r'Time\.deltaTime', '(float)delta', result)
        result = re.sub(r'Time\.fixedDeltaTime', '(float)delta', result)
        result = re.sub(r'Debug\.Log\s*\(', 'GD.Print(', result)
        result = re.sub(r'Debug\.LogWarning\s*\(', 'GD.PrintWarn(', result)
        result = re.sub(r'Debug\.LogError\s*\(', 'GD.PrintErr(', result)
        result = re.sub(r'Application\.quit\s*\(\s*\)', 'GetTree().Quit()', result)
        
        # Component access - preserve type parameter
        result = re.sub(r'GetComponent\s*<\s*(\w+)\s*>', r'GetNode<\1>()', result)
        
        # Physics
        result = re.sub(r'\.velocity\b', '.LinearVelocity', result)
        result = re.sub(r'\.angularVelocity\b', '.AngularVelocity', result)
        result = re.sub(r'\.AddForce\s*\(', '.ApplyCentralImpulse(', result)
        result = re.sub(r'\.AddTorque\s*\(', '.ApplyTorqueImpulse(', result)
        
        # Add 'partial' keyword to class if not present
        if re.match(r'\s*(public\s+)?class\s+\w+', result) and 'partial' not in result:
            result = re.sub(r'(public\s+)?class\s+', r'\1partial class ', result)
        
        # Add [Export] hint for public fields
        if re.match(r'\s*public\s+\w+\s+\w+\s*[;=]', result):
            indent = len(result) - len(result.lstrip())
            result = ' ' * indent + '// [Export] Consider adding for editor visibility\n' + result
        
        return result


def convert_file(input_path: str, output_path: str) -> ConversionResult:
    """Convert a Unity C# file to Godot C#."""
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
        print("Usage: python convert_v2.py <input_file.cs> <output_file.cs>")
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
            for todo in set(result.todos):  # Deduplicate
                print(f"  - {todo}")
        
    except FileNotFoundError as e:
        print(f"✗ Error: File not found - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)
