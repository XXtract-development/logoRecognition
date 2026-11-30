SELECT r.t3777_code, count(*) FILTER (WHERE r.active) AS actief, count(DISTINCT s.reference_logo_id) FILTER (WHERE r.active) AS actief_met_siglip2
FROM reference_logos r LEFT JOIN reference_embeddings_siglip2 s ON s.reference_logo_id = r.id
WHERE r.t3777_code IN ('TRIMAN','GREEN_DOT') GROUP BY 1 ORDER BY 1;
