package com.example.taskmanagement.controller;

import com.example.taskmanagement.entity.Task;
import com.example.taskmanagement.entity.User;
import com.example.taskmanagement.service.TaskService;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api")
@CrossOrigin(origins = "http://localhost:3000")
public class TaskController {

    private final TaskService taskService;

    public TaskController(TaskService taskService) {
        this.taskService = taskService;
    }

    // 1. Create a User
    @PostMapping("/users")
    public User createUser(@RequestBody User user) {
        return taskService.createUser(user);
    }

    // 2. Get All Users
    @GetMapping("/users")
    public List<User> getUsers() {
        return taskService.getAllUsers();
    }


    // 3. Create a Task for a specific User
    @PostMapping("/users/{userId}/tasks")
    public Task createTask(@PathVariable Long userId, @RequestBody Task task) {
        return taskService.createTaskForUser(userId, task);
    }


    // 4. Get All Tasks
    @GetMapping("/tasks")
    public List<Task> getTasks() {
        return taskService.getAllTasks();
    }


    // 5. Mark Task as COMPLETED
    @PutMapping("/tasks/{taskId}/complete")
    public Task completeTask(@PathVariable Long taskId) {
        return taskService.markTaskCompleted(taskId);
    }


    // 6. Delete a Task
    @DeleteMapping("/tasks/{taskId}")
    public String deleteTask(@PathVariable Long taskId) {
        taskService.deleteTask(taskId);
        return "Task deleted successfully!";
    }
}

