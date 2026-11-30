SELECT (SELECT count(*) FROM logos) logos, (SELECT count(*) FROM logos WHERE is_active) logos_actief,
 (SELECT count(*) FROM reference_logos) refs, (SELECT count(*) FROM reference_logos WHERE active) refs_actief,
 (SELECT count(*) FROM reference_embeddings) emb, (SELECT max(created_at) FROM reference_logos) laatste_ref,
 (SELECT count(*) FROM reference_candidates) kandidaten, (SELECT count(*) FROM logo_images) logo_images,
 (SELECT count(*) FROM gold_set_records) gold, (SELECT md5(string_agg(t3777_code||variant_label||storage_path||active::text, ',' ORDER BY t3777_code, variant_label)) FROM reference_logos) refs_md5;
