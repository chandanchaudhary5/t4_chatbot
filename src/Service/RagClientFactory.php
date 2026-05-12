<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Service;

use GuzzleHttp\ClientInterface;
use Psr\Log\LoggerInterface;

final class RagClientFactory {

  public static function create(ClientInterface $http, LoggerInterface $logger): RagClient {
    $baseUrl = getenv('T4_CHATBOT_RAG_SERVICE_URL') ?: 'http://localhost:8001';
    $qTimeout = (int) (getenv('T4_CHATBOT_QUERY_TIMEOUT') ?: 30);
    $iTimeout = (int) (getenv('T4_CHATBOT_INGEST_TIMEOUT') ?: 120);
    return new RagClient($http, $baseUrl, $qTimeout, $iTimeout, $logger);
  }

}
