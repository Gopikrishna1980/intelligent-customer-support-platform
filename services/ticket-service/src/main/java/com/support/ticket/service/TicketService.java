package com.support.ticket.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.google.cloud.spring.pubsub.core.PubSubTemplate;
import com.support.ticket.dto.CreateTicketRequest;
import com.support.ticket.dto.TicketResponse;
import com.support.ticket.model.Ticket;
import com.support.ticket.repository.TicketRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;

@Service
@RequiredArgsConstructor
@Slf4j
public class TicketService {

    private final TicketRepository ticketRepository;
    private final PubSubTemplate pubSubTemplate;
    private final ObjectMapper objectMapper;

    private static final String TICKET_TOPIC = "ticket-events";

    public Mono<TicketResponse> createTicket(CreateTicketRequest request, Long userId) {
        log.info("Creating ticket for user: {}", userId);

        Ticket ticket = Ticket.builder()
                .title(request.getTitle())
                .description(request.getDescription())
                .priority(request.getPriority())
                .category(request.getCategory())
                .status(Ticket.Status.OPEN)
                .userId(userId)
                .build();

        return ticketRepository.save(ticket)
                .doOnSuccess(saved -> {
                    publishTicketEvent("TICKET_CREATED", saved);
                    log.info("Ticket created: {}", saved.getId());
                })
                .map(TicketResponse::fromEntity);
    }

    public Mono<TicketResponse> getTicketById(Long id) {
        return ticketRepository.findById(id)
                .map(TicketResponse::fromEntity)
                .switchIfEmpty(Mono.error(new RuntimeException("Ticket not found")));
    }

    public Flux<TicketResponse> getTicketsByUser(Long userId) {
        return ticketRepository.findByUserId(userId)
                .map(TicketResponse::fromEntity);
    }

    public Flux<TicketResponse> getTicketsByAgent(Long agentId) {
        return ticketRepository.findByAgentId(agentId)
                .map(TicketResponse::fromEntity);
    }

    public Flux<TicketResponse> getTicketsByStatus(Ticket.Status status) {
        return ticketRepository.findByStatus(status)
                .map(TicketResponse::fromEntity);
    }

    public Mono<TicketResponse> updateTicketStatus(Long id, Ticket.Status status) {
        return ticketRepository.findById(id)
                .flatMap(ticket -> {
                    ticket.setStatus(status);
                    if (status == Ticket.Status.RESOLVED || status == Ticket.Status.CLOSED) {
                        ticket.setResolvedAt(LocalDateTime.now());
                    }
                    return ticketRepository.save(ticket);
                })
                .doOnSuccess(saved -> {
                    publishTicketEvent("TICKET_STATUS_UPDATED", saved);
                    log.info("Ticket {} status updated to {}", id, status);
                })
                .map(TicketResponse::fromEntity);
    }

    public Mono<TicketResponse> assignTicket(Long ticketId, Long agentId) {
        return ticketRepository.findById(ticketId)
                .flatMap(ticket -> {
                    ticket.setAgentId(agentId);
                    ticket.setStatus(Ticket.Status.IN_PROGRESS);
                    return ticketRepository.save(ticket);
                })
                .doOnSuccess(saved -> {
                    publishTicketEvent("TICKET_ASSIGNED", saved);
                    log.info("Ticket {} assigned to agent {}", ticketId, agentId);
                })
                .map(TicketResponse::fromEntity);
    }

    public Mono<Void> deleteTicket(Long id) {
        return ticketRepository.findById(id)
                .flatMap(ticket -> {
                    publishTicketEvent("TICKET_DELETED", ticket);
                    return ticketRepository.deleteById(id);
                })
                .doOnSuccess(v -> log.info("Ticket deleted: {}", id));
    }

    private void publishTicketEvent(String eventType, Ticket ticket) {
        try {
            Map<String, Object> event = new HashMap<>();
            event.put("eventType", eventType);
            event.put("ticketId", ticket.getId());
            event.put("userId", ticket.getUserId());
            event.put("agentId", ticket.getAgentId());
            event.put("status", ticket.getStatus().name());
            event.put("priority", ticket.getPriority().name());
            event.put("timestamp", LocalDateTime.now().toString());

            String message = objectMapper.writeValueAsString(event);
            pubSubTemplate.publish(TICKET_TOPIC, message);
            log.debug("Published event: {} for ticket: {}", eventType, ticket.getId());
        } catch (Exception e) {
            log.error("Failed to publish ticket event", e);
        }
    }

    public Mono<Map<String, Long>> getTicketStats() {
        return Flux.fromArray(Ticket.Status.values())
                .flatMap(status -> 
                    ticketRepository.countByStatus(status)
                        .map(count -> Map.entry(status.name(), count))
                )
                .collectMap(Map.Entry::getKey, Map.Entry::getValue);
    }
}
