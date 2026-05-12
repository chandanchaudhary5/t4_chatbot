<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Plugin\QueueWorker;

use Drupal\Core\Plugin\ContainerFactoryPluginInterface;
use Drupal\Core\Queue\QueueWorkerBase;
use Drupal\t4_chatbot\Service\IngestionService;
use Symfony\Component\DependencyInjection\ContainerInterface;

/**
 * @QueueWorker(
 *   id = "t4_chatbot_ingest",
 *   title = @Translation("T4 Chatbot ingest queue"),
 *   cron = {"time" = 60}
 * )
 */
final class T4ChatbotIngestQueue extends QueueWorkerBase implements ContainerFactoryPluginInterface {

  public function __construct(
    array $configuration,
    string $plugin_id,
    array $plugin_definition,
    private readonly IngestionService $ingestion,
  ) {
    parent::__construct($configuration, $plugin_id, $plugin_definition);
  }

  public static function create(ContainerInterface $container, array $configuration, $plugin_id, $plugin_definition): self {
    return new self($configuration, $plugin_id, $plugin_definition, $container->get('t4_chatbot.ingestion'));
  }

  public function processItem($data): void {
    $op = $data['op'] ?? 'upsert';
    $nodeId = (int) ($data['node_id'] ?? 0);
    $lang = (string) ($data['lang'] ?? 'en');
    if ($nodeId === 0) {
      return;
    }
    match ($op) {
      'upsert' => $this->ingestion->upsert($nodeId, $lang, FALSE),
      'delete' => $this->ingestion->delete($nodeId, $lang),
      default => NULL,
    };
  }

}
