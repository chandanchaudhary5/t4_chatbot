<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Service;

use Drupal\Core\Entity\EntityTypeManagerInterface;
use Drupal\node\NodeInterface;
use Psr\Log\LoggerInterface;

final class IngestionService {

  /**
   * Languages the sidecar will accept. The site may carry translations in
   * additional languages (e.g. `iu` Inuktitut on Nunavut sites) but the
   * POC's embedding model is bilingual EN/FR only — others are skipped.
   */
  private const SUPPORTED_LANGS = ['en', 'fr'];

  public function __construct(
    private readonly EntityTypeManagerInterface $entityTypeManager,
    private readonly NodePayloadBuilder $builder,
    private readonly RagClient $rag,
    private readonly SyncStateStore $syncState,
    private readonly LoggerInterface $logger,
  ) {}

  public function upsert(int $nodeId, string $lang, bool $force = FALSE): void {
    if (!in_array($lang, self::SUPPORTED_LANGS, TRUE)) {
      return;
    }
    /** @var NodeInterface|null $node */
    $node = $this->entityTypeManager->getStorage('node')->load($nodeId);
    if ($node === NULL || $node->bundle() !== 'job_position') {
      return;
    }
    if (!$node->hasTranslation($lang)) {
      return;
    }
    $translation = $node->getTranslation($lang);
    if (!$translation->isPublished()) {
      // Unpublished translations should be removed from the index.
      $this->delete($nodeId, $lang);
      return;
    }
    $payload = $this->builder->build($node, $lang);
    if (!$force && $this->syncState->getHash($nodeId, $lang) === $payload['content_hash']) {
      return;
    }
    $n = $this->rag->ingest($payload);
    $this->syncState->setHash($nodeId, $lang, $payload['content_hash']);
    $this->logger->info('Indexed node @nid lang=@lang chunks=@n', [
      '@nid' => $nodeId, '@lang' => $lang, '@n' => $n,
    ]);
  }

  public function delete(int $nodeId, string $lang): void {
    if (!in_array($lang, self::SUPPORTED_LANGS, TRUE)) {
      return;
    }
    $this->rag->delete($nodeId, $lang);
    $this->syncState->clear($nodeId, $lang);
    $this->logger->info('Removed node @nid lang=@lang', [
      '@nid' => $nodeId, '@lang' => $lang,
    ]);
  }

}
