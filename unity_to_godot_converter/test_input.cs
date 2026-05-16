using UnityEngine;

public class PlayerController : MonoBehaviour
{
    [Header("Movement Settings")]
    public float speed = 5.0f;
    public float jumpForce = 7.0f;
    
    [Header("References")]
    public Rigidbody rb;
    public Animator animator;
    
    private bool isGrounded;
    private float horizontalInput;
    private float verticalInput;
    
    void Start()
    {
        rb = GetComponent<Rigidbody>();
        Debug.Log("Player initialized!");
    }
    
    void Update()
    {
        // Get input
        horizontalInput = Input.GetAxis("Horizontal");
        verticalInput = Input.GetAxis("Vertical");
        
        // Movement
        Vector3 movement = new Vector3(horizontalInput, 0, verticalInput);
        transform.Translate(movement * speed * Time.deltaTime);
        
        // Jump
        if (Input.GetButtonDown("Jump") && isGrounded)
        {
            rb.AddForce(Vector3.up * jumpForce, ForceMode.Impulse);
            isGrounded = false;
        }
        
        // Animation
        animator.SetFloat("Speed", movement.magnitude);
        animator.SetBool("IsGrounded", isGrounded);
        
        // Rotation
        if (movement != Vector3.zero)
        {
            Quaternion targetRotation = Quaternion.LookRotation(movement);
            transform.rotation = Quaternion.Slerp(transform.rotation, targetRotation, 0.1f);
        }
    }
    
    void FixedUpdate()
    {
        // Physics updates here
    }
    
    void OnCollisionEnter(Collision collision)
    {
        if (collision.gameObject.CompareTag("Ground"))
        {
            isGrounded = true;
        }
    }
    
    void OnDestroy()
    {
        Debug.Log("Player destroyed!");
    }
}
