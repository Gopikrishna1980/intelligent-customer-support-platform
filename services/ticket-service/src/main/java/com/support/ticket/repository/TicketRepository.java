package com.support.ticket.repository;

import com.support.ticket.model.Ticket;
import org.springframework.data.r2dbc.repository.Query;
import org.springframework.data.r2dbc.repository.R2dbcRepository;
import org.springframework.stereotype.Repository;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

@Repository
public interface TicketRepository extends R2dbcRepository<Ticket, Long> {

    Flux<Ticket> findByUserId(Long userId);

    Flux<Ticket> findByAgentId(Long agentId);

    Flux<Ticket> findByStatus(Ticket.Status status);

    @Query("SELECT * FROM tickets WHERE status = :status AND priority = :priority")
    Flux<Ticket> findByStatusAndPriority(Ticket.Status status, Ticket.Priority priority);

    @Query("SELECT COUNT(*) FROM tickets WHERE status = :status")
    Mono<Long> countByStatus(Ticket.Status status);
}
