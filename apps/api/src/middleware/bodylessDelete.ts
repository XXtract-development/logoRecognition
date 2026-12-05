import type { FastifyRequest } from 'fastify';

/** Fastify 5 rejects a DELETE with a JSON content type and no body; without a body there is nothing to parse. */
export async function ignoreBodylessDeleteContentType(request: FastifyRequest): Promise<void> {
  const { 'content-length': length, 'transfer-encoding': encoding } = request.headers;
  if (request.method === 'DELETE' && length === undefined && encoding === undefined) {
    delete request.headers['content-type'];
  }
}
