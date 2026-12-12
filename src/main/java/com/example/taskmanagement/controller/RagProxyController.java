package com.example.taskmanagement.controller;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;
import java.util.UUID;

/**
 * Integrates the Python FastAPI ShopEasy RAG engine into the Spring Boot backend
 * so clients can access both Task Management and RAG Customer Support on port 8080.
 */
@RestController
@RequestMapping("/api")
@CrossOrigin(origins = "http://localhost:3000")
public class RagProxyController {

    private final HttpClient httpClient;
    private final String ragServiceBaseUrl;

    public RagProxyController(
            @Value("${rag.service.url:http://localhost:8000}") String ragServiceBaseUrl) {
        this.ragServiceBaseUrl = ragServiceBaseUrl.replaceAll("/+$", "");
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(10))
                .build();
    }

    @GetMapping("/health")
    public ResponseEntity<String> getRagHealth() {
        return forwardJsonRequest("GET", "/api/health", null);
    }

    @GetMapping("/documents")
    public ResponseEntity<String> listDocuments() {
        return forwardJsonRequest("GET", "/api/documents", null);
    }

    @PostMapping(value = "/documents/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<String> uploadDocument(@RequestParam("file") MultipartFile file) {
        if (file == null || file.isEmpty()) {
            return ResponseEntity.badRequest()
                    .contentType(MediaType.APPLICATION_JSON)
                    .body("{\"detail\":\"Uploaded file is empty.\"}");
        }

        String boundary = "----ShopEasyBoundary" + UUID.randomUUID();
        try {
            byte[] multipartBody = buildMultipartPayload(boundary, file);
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(ragServiceBaseUrl + "/api/documents/upload"))
                    .timeout(Duration.ofSeconds(60))
                    .header("Content-Type", "multipart/form-data; boundary=" + boundary)
                    .POST(HttpRequest.BodyPublishers.ofByteArray(multipartBody))
                    .build();

            HttpResponse<String> response = httpClient.send(
                    request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            return ResponseEntity.status(response.statusCode())
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(response.body());
        } catch (IOException | InterruptedException e) {
            if (e instanceof InterruptedException) {
                Thread.currentThread().interrupt();
            }
            return serviceUnavailableResponse(e);
        }
    }

    @DeleteMapping("/documents/{documentId}")
    public ResponseEntity<String> deleteDocument(@PathVariable String documentId) {
        return forwardJsonRequest("DELETE", "/api/documents/" + documentId, null);
    }

    @PostMapping(value = "/chat", consumes = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<String> chat(@RequestBody String payload) {
        return forwardJsonRequest("POST", "/api/chat", payload);
    }

    private ResponseEntity<String> forwardJsonRequest(String method, String path, String body) {
        try {
            HttpRequest.Builder builder = HttpRequest.newBuilder()
                    .uri(URI.create(ragServiceBaseUrl + path))
                    .timeout(Duration.ofSeconds(60));

            if ("POST".equals(method)) {
                builder.header(HttpHeaders.CONTENT_TYPE, MediaType.APPLICATION_JSON_VALUE)
                        .POST(HttpRequest.BodyPublishers.ofString(
                                body != null ? body : "{}", StandardCharsets.UTF_8));
            } else if ("DELETE".equals(method)) {
                builder.DELETE();
            } else {
                builder.GET();
            }

            HttpResponse<String> response = httpClient.send(
                    builder.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            return ResponseEntity.status(response.statusCode())
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(response.body());
        } catch (IOException | InterruptedException e) {
            if (e instanceof InterruptedException) {
                Thread.currentThread().interrupt();
            }
            return serviceUnavailableResponse(e);
        }
    }

    private byte[] buildMultipartPayload(String boundary, MultipartFile file) throws IOException {
        String filename = file.getOriginalFilename() != null ? file.getOriginalFilename() : "document";
        String contentType = file.getContentType() != null
                ? file.getContentType()
                : MediaType.APPLICATION_OCTET_STREAM_VALUE;

        ByteArrayOutputStream out = new ByteArrayOutputStream();
        String header = "--" + boundary + "\r\n"
                + "Content-Disposition: form-data; name=\"file\"; filename=\"" + filename.replace("\"", "_") + "\"\r\n"
                + "Content-Type: " + contentType + "\r\n\r\n";
        out.write(header.getBytes(StandardCharsets.UTF_8));
        out.write(file.getBytes());
        out.write(("\r\n--" + boundary + "--\r\n").getBytes(StandardCharsets.UTF_8));
        return out.toByteArray();
    }

    private ResponseEntity<String> serviceUnavailableResponse(Exception e) {
        String safeMsg = e.getMessage() != null ? e.getMessage().replace("\"", "'") : "RAG backend unreachable";
        String json = "{\"detail\":\"ShopEasy RAG service unavailable at " + ragServiceBaseUrl
                + ": " + safeMsg + "\"}";
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .contentType(MediaType.APPLICATION_JSON)
                .body(json);
    }
}
