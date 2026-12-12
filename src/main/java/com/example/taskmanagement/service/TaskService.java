package com.example.taskmanagement.service;


import com.example.taskmanagement.entity.Task;
import com.example.taskmanagement.entity.User;
import com.example.taskmanagement.repository.TaskRepository;
import com.example.taskmanagement.repository.UserRepository;
import org.springframework.stereotype.Service;


import java.util.List;


@Service
public class TaskService {


    private final TaskRepository taskRepo;
    private final UserRepository userRepo;


    // Constructor Injection
    public TaskService(TaskRepository taskRepo, UserRepository userRepo) {
        this.taskRepo = taskRepo;
        this.userRepo = userRepo;
    }
 public User createUser(User user) {
        return userRepo.save(user);
    }


    public List<User> getAllUsers() {
        return userRepo.findAll();
    }


    public Task createTaskForUser(Long userId, Task task) {
        User user = userRepo.findById(userId)
                .orElseThrow(() -> new RuntimeException("User not found with ID: " + userId));
        task.setStatus("PENDING");
        task.setUser(user);
        return taskRepo.save(task);
    }


    public List<Task> getAllTasks() {
        return taskRepo.findAll();
    }


    public Task markTaskCompleted(Long taskId) {
        Task task = taskRepo.findById(taskId)
                .orElseThrow(() -> new RuntimeException("Task not found with ID: " + taskId));
        task.setStatus("COMPLETED");
        return taskRepo.save(task);
   }


    public void deleteTask(Long taskId) {
        taskRepo.deleteById(taskId);
    }
}
