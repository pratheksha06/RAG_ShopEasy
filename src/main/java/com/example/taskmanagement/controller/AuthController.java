
package com.example.taskmanagement.controller;

import com.example.taskmanagement.entity.AuthUser;
import com.example.taskmanagement.service.AuthService;

import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;

import java.util.Map;

@RestController
@RequestMapping("/user")
@CrossOrigin(origins = "http://localhost:3000")
public class AuthController {

    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    // Signup
    @PostMapping
    public ResponseEntity<?> registerUser(
            @RequestBody AuthUser user) {

        try {
            AuthUser savedUser =
                    authService.registerUser(user);

            return ResponseEntity.ok(Map.of(
                    "id", savedUser.getId(),
                    "username", savedUser.getUsername(),
                    "email", savedUser.getEmail(),
                    "message", "Signup successful"
            ));

        } catch (org.springframework.dao.DataIntegrityViolationException e) {

            return ResponseEntity.badRequest().body(
                    Map.of("message",
                    "Username or email already exists")
            );
        }
    }

    // Login using email and password
    @PostMapping("/login")
    public ResponseEntity<?> loginUser(
            @RequestBody Map<String, String> request) {

        String email = request.get("email");
        String password = request.get("password");

        if (email == null || password == null ||
                email.isBlank() || password.isBlank()) {

            return ResponseEntity.badRequest().body(
                    Map.of("message",
                    "Email and password are required")
            );
        }

        return authService.loginUser(email, password)
                .map(user -> ResponseEntity.ok(Map.of(
                        "id", user.getId(),
                        "username", user.getUsername(),
                        "email", user.getEmail(),
                        "message", "Login successful"
                )))
                .orElseGet(() -> ResponseEntity
                        .status(401)
                        .body(Map.of(
                                "message",
                                "Invalid email or password"
                        )));
    }
}
