# Unity to Godot C# Converter

A **partial translator** that converts Unity C# scripts into Godot C# skeleton code with helpful TODO comments for manual completion.

## Philosophy

This tool follows the "conversion assistant" approach rather than attempting full automatic conversion:

- ✅ **Preserves original code structure** - doesn't break syntax
- ✅ **Adds helpful TODO comments** above lines needing manual conversion  
- ✅ **Performs safe replacements** where 1:1 mapping exists
- ✅ **Generates usable skeleton code** that compiles in Godot
- ❌ **Does NOT attempt full automation** - engine differences are too significant

## Quick Start

```bash
# Convert a single file
python convert_v2.py PlayerController.cs PlayerController_godot.cs

# Output shows what needs manual work
✓ Conversion complete: PlayerController_godot.cs

📋 TODOs (7):
  - Replace Rigidbody with RigidBody3D or CharacterBody3D
  - Replace Animator with AnimationTree
  - Configure InputMap action 'Horizontal' in Project Settings
  - Use AnimationTree parameters instead of SetFloat
  ...
```

## What Gets Converted Automatically

### Class Inheritance
```csharp
// Unity
public class Player : MonoBehaviour

// Godot (auto-detected based on usage)
public partial class Player : Node3D
```

### Lifecycle Methods
| Unity | Godot |
|-------|-------|
| `Start()` | `_Ready()` |
| `Update()` | `_Process(double delta)` |
| `FixedUpdate()` | `_PhysicsProcess(double delta)` |
| `OnDestroy()` | `_ExitTree()` |
| `OnEnable()` | `_EnterTree()` |

### Common APIs
| Unity | Godot |
|-------|-------|
| `transform` | `Transform` |
| `gameObject` | `this` |
| `Time.deltaTime` | `(float)delta` |
| `Debug.Log()` | `GD.Print()` |
| `GetComponent<T>()` | `GetNode<T>()` |
| `.velocity` | `.LinearVelocity` |
| `.AddForce()` | `.ApplyCentralImpulse()` |
| `Application.Quit()` | `GetTree().Quit()` |

## What Needs Manual Conversion (TODOs Added)

### Component Types
```csharp
// Original Unity
public Rigidbody rb;
public Animator animator;

// Converted (with TODO comment above)
// TODO: Replace Rigidbody with RigidBody3D or CharacterBody3D
public Rigidbody rb;
// TODO: Replace Animator with AnimationTree  
public Animator animator;
```

### Input System
```csharp
// Original Unity
float move = Input.GetAxis("Horizontal");

// Converted (with TODO comment)
// TODO: Configure InputMap action 'Horizontal' in Project Settings
float move = Input.GetAxis("Horizontal");

// You need to:
// 1. Open Project Settings → Input Map
// 2. Add actions like "move_right", "move_left"
// 3. Use: Input.GetActionStrength("move_right")
```

### Animation
```csharp
// Original Unity
animator.SetFloat("Speed", speed);

// Converted (with TODO comment)
// TODO: Use AnimationTree parameters instead of SetFloat
animator.SetFloat("Speed", speed);

// You need to:
// 1. Create an AnimationTree node
// 2. Set up parameters in the tree
// 3. Use: animTree.Set("parameters/Speed", speed)
```

## Project Structure

```
unity_to_godot_converter/
├── README.md           # This file
├── convert.py          # Original version (has issues)
├── convert_v2.py       # Recommended version (line-by-line)
├── test_input.cs       # Example Unity script
└── test_output_v2.cs   # Converted example
```

## Integration with UniDot

To integrate this into the UniDot plugin pipeline:

1. **Run converter on imported C# scripts**
   ```bash
   python convert_v2.py imported_script.cs converted_script.cs
   ```

2. **Replace original or save alongside**
   - Option A: Replace `.cs` files in import directory
   - Option B: Save as `_godot.cs` variants

3. **User reviews TODOs** in the converted scripts

4. **Manual completion** of engine-specific logic

## Limitations

⚠️ **This tool does NOT handle:**
- Complex Unity API calls (SceneManager, Physics.Raycast, etc.)
- Custom editor scripts
- Shaders (HLSL → Godot shader language)
- Prefab instantiation patterns
- Coroutine conversions
- Unity-specific attributes beyond `[Header]`

## Development Roadmap

### Phase 1 ✅ (Complete)
- [x] Basic pattern matching
- [x] Lifecycle method conversion
- [x] Property/field mapping
- [x] TODO comment generation

### Phase 2 (Next Steps)
- [ ] Expand API mappings (more Unity → Godot equivalents)
- [ ] Better collision/trigger detection
- [ ] Navigation system conversions
- [ ] Particle system hints

### Phase 3 (Advanced)
- [ ] Optional compatibility shim layer
- [ ] Batch processing for entire projects
- [ ] Configuration file for custom mappings
- [ ] Integration tests with sample Unity projects

## Contributing

This is designed to be a **practical, merge-request worthy** addition to UniDot.

**Good contributions:**
- New pattern mappings
- Better TODO messages
- Edge case handling
- Test cases from real Unity projects

**Avoid:**
- Over-engineering
- Attempting full automation
- Breaking existing functionality

## License

MIT License - feel free to use, modify, and contribute back to UniDot!
