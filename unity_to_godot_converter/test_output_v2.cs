using Godot;
using UnityEngine;

public partial class PlayerController : Node3D
{
    [Header("Movement Settings")]
    // [Export] Consider adding for editor visibility
    public float speed = 5.0f;
    // [Export] Consider adding for editor visibility
    public float jumpForce = 7.0f;
    
    [Header("References")]
    // TODO: Replace Rigidbody with RigidBody3D or CharacterBody3D
    // [Export] Consider adding for editor visibility
    public Rigidbody rb;
    // TODO: Replace Animator with AnimationTree
    // [Export] Consider adding for editor visibility
    public Animator animator;
    
    private bool isGrounded;
    private float horizontalInput;
    private float verticalInput;
    
    public override void _Ready()
    {
        // TODO: Replace Rigidbody with RigidBody3D or CharacterBody3D
        rb = GetNode<Rigidbody>()();
        GD.Print("Player initialized!");
    }
    
    public override void _Process(double delta)
    {
        // Get input
        // TODO: Configure InputMap action 'Horizontal' in Project Settings
        horizontalInput = Input.GetAxis("Horizontal");
        // TODO: Configure InputMap action 'Vertical' in Project Settings
        verticalInput = Input.GetAxis("Vertical");
        
        // Movement
        Vector3 movement = new Vector3(horizontalInput, 0, verticalInput);
        Transform.Translate(movement * speed * (float)delta);
        
        // Jump
        // TODO: Replace Input.GetButtonDown with Input.IsActionJustPressed()
        if (Input.GetButtonDown("Jump") && isGrounded)
        {
            rb.ApplyCentralImpulse(Vector3.up * jumpForce, ForceMode.Impulse);
            isGrounded = false;
        }
        
        // Animation
        // TODO: Use AnimationTree parameters instead of SetFloat
        animator.SetFloat("Speed", movement.magnitude);
        // TODO: Use AnimationTree parameters instead of SetBool
        animator.SetBool("IsGrounded", isGrounded);
        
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
