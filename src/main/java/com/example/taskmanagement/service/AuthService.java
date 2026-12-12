
package com.example.taskmanagement.service;

import com.example.taskmanagement.entity.AuthUser;
import com.example.taskmanagement.repository.AuthUserRepository;

import org.springframework.stereotype.Service;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.util.Optional;

@Service
public class AuthService {

    private final AuthUserRepository authUserRepo;
    private final PasswordEncoder passwordEncoder;

    public AuthService(
            AuthUserRepository authUserRepo,
            PasswordEncoder passwordEncoder) {

        this.authUserRepo = authUserRepo;
        this.passwordEncoder = passwordEncoder;
    }

    // Signup
    public AuthUser registerUser(AuthUser user) {

        user.setPassword(
            passwordEncoder.encode(user.getPassword())
        );

        return authUserRepo.save(user);
    }

    // Login using email and password
    public Optional<AuthUser> loginUser(
            String email, String password) {

        Optional<AuthUser> user =
                authUserRepo.findByEmail(email);

        if (user.isPresent() &&
                passwordEncoder.matches(
                    password,
                    user.get().getPassword()
                )) {

            return user;
        }

        return Optional.empty();
    }
}
