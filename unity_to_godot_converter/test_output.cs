using Godot;
using UnityEngine;

public partial class PlayerController : Node3D
{
    [Header("Movement Settings")]
    // [Export] Consider adding Export attribute for Godot editor
    public float speed = 5.0f;
    // [Export] Consider adding Export attribute for Godot editor
    public float jumpForce = 7.0f;
    
    [Header("References")]
    public /* TODO: Replace Rigidbody with RigidBody3D or CharacterBody3D */ rb;
    public /* TODO: Replace Animator with AnimationTree */ animator;
    
    private bool isGrounded;
    private float horizontalInput;
    private float verticalInput;
    
    public override void _Ready()
    {
        rb = GetNode</* TODO: Replace Rigidbody with RigidBody3D or CharacterBody3D */>()();
        GD.Print("Player initialized!");
    }
    
    public override void _Process(double delta)
    {
        // Get input
        horizontalInput = /* TODO: Replace Input.GetAxis with InputMap actions */;
        verticalInput = /* TODO: Replace Input.GetAxis with InputMap actions */;
        
        // Movement
        Vector3 movement = new Vector3(horizontalInput, 0, verticalInput);
        Transform.Translate(movement * speed * (float)delta);
        
        // Jump
        if (/* TODO: Replace Input.GetButtonDown with Input.IsActionJustPressed() */ && isGrounded)
        {
            rb.ApplyCentralImpulse(Vector3.up * jumpForce, ForceMode.Impulse);
            isGrounded = false;
        }
        
        // Animation
        animator/* TODO: Use AnimationTree parameters - originally .SetFloat( */"Speed", movement.magnitude);
        animator/* TODO: Use AnimationTree parameters - originally .SetBool( */"IsGrounded", isGrounded);
        
        // Rotation
        if (movement != Vector3.zero)
        {
            Quaternion targetRotation = Quaternion.LookRotation(movement);
            Transform.rotation = Quaternion.Slerp(Transform.rotation, targetRotation, 0.1f);
        }
    }
    
    public override void _PhysicsProcess(double delta)
    {
        // Physics updates here
    }
    
    void OnCollisionEnter(Collision collision)
    {
        if (collision.this.CompareTag("Ground"))
        {
            isGrounded = true;
        }
    }
    
    public override void _ExitTree()
    {
        GD.Print("Player destroyed!");
    }
}
