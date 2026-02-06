package com.support.ticket.controller;

import com.support.ticket.dto.CreateTicketRequest;
import com.support.ticket.dto.TicketResponse;
import com.support.ticket.model.Ticket;
import com.support.ticket.service.TicketService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.Map;

@RestController
@RequestMapping("/api/tickets")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class TicketController {

    private final TicketService ticketService;

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Mono<TicketResponse> createTicket(
            @Valid @RequestBody CreateTicketRequest request,
            @RequestHeader("X-User-Id") Long userId
    ) {
        return ticketService.createTicket(request, userId);
    }

    @GetMapping("/{id}")
    public Mono<TicketResponse> getTicket(@PathVariable Long id) {
        return ticketService.getTicketById(id);
    }

    @GetMapping("/user/{userId}")
    public Flux<TicketResponse> getUserTickets(@PathVariable Long userId) {
        return ticketService.getTicketsByUser(userId);
    }

    @GetMapping("/agent/{agentId}")
    public Flux<TicketResponse> getAgentTickets(@PathVariable Long agentId) {
        return ticketService.getTicketsByAgent(agentId);
    }

    @GetMapping("/status/{status}")
    public Flux<TicketResponse> getTicketsByStatus(@PathVariable Ticket.Status status) {
        return ticketService.getTicketsByStatus(status);
    }

    @PutMapping("/{id}/status")
    public Mono<TicketResponse> updateStatus(
            @PathVariable Long id,
            @RequestBody Map<String, String> request
    ) {
        Ticket.Status status = Ticket.Status.valueOf(request.get("status"));
        return ticketService.updateTicketStatus(id, status);
    }

    @PutMapping("/{id}/assign")
    public Mono<TicketResponse> assignTicket(
            @PathVariable Long id,
            @RequestBody Map<String, Long> request
    ) {
        Long agentId = request.get("agentId");
        return ticketService.assignTicket(id, agentId);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public Mono<Void> deleteTicket(@PathVariable Long id) {
        return ticketService.deleteTicket(id);
    }

    @GetMapping("/stats")
    public Mono<Map<String, Long>> getStats() {
        return ticketService.getTicketStats();
    }
}
