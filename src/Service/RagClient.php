<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Service;

use GuzzleHttp\ClientInterface;
use GuzzleHttp\Exception\GuzzleException;
use Psr\Log\LoggerInterface;

final class RagClient {

  public function __construct(
    private readonly ClientInterface $httpClient,
    private readonly string $baseUrl,
    private readonly int $queryTimeout,
    private readonly int $ingestTimeout,
    private readonly ?LoggerInterface $logger = NULL,
  ) {}

  /**
   * @return array{answer:string, fallback:bool, sources:array}
   */
  public function query(string $question, string $lang): array {
    try {
      $response = $this->httpClient->request('POST', $this->url('/query'), [
        'json'    => ['question' => $question, 'lang' => $lang],
        'timeout' => $this->queryTimeout,
      ]);
      $data = json_decode((string) $response->getBody(), TRUE);
      return $data + ['answer' => '', 'fallback' => FALSE, 'sources' => []];
    }
    catch (GuzzleException $e) {
      $this->logger?->error('rag query failed: @msg', ['@msg' => $e->getMessage()]);
      return [
        'answer'   => 'Please contact support@gov.nu.ca',
        'fallback' => TRUE,
        'sources'  => [],
      ];
    }
  }

  public function ingest(array $payload): int {
    $response = $this->httpClient->request('POST', $this->url('/ingest'), [
      'json'    => $payload,
      'timeout' => $this->ingestTimeout,
    ]);
    $data = json_decode((string) $response->getBody(), TRUE);
    return (int) ($data['chunks_indexed'] ?? 0);
  }

  public function delete(int $nodeId, string $lang): void {
    $this->httpClient->request('DELETE', $this->url("/ingest/{$nodeId}/{$lang}"), [
      'timeout' => $this->queryTimeout,
    ]);
  }

  private function url(string $path): string {
    return rtrim($this->baseUrl, '/') . $path;
  }

}
