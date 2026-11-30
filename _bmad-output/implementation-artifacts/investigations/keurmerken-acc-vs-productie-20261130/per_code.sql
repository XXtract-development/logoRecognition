-- per code: actieve referenties, met embedding, en logos-rij
SELECT r.field_type, r.t3777_code,
       count(*) FILTER (WHERE r.active)                          AS actief,
       count(*) FILTER (WHERE NOT r.active)                      AS inactief,
       count(DISTINCT e.reference_logo_id) FILTER (WHERE r.active) AS actief_met_embedding,
       min(r.created_at)::date AS eerste, max(r.created_at)::date AS laatste
FROM reference_logos r
LEFT JOIN reference_embeddings e ON e.reference_logo_id = r.id
GROUP BY 1,2 ORDER BY 1,2;
