<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Commands;

use Drupal\Core\Database\Connection;
use Drupal\Core\Entity\EntityTypeManagerInterface;
use Drupal\Core\Language\LanguageManagerInterface;
use Drupal\t4_chatbot\Service\IngestionService;
use Drupal\t4_chatbot\Service\SyncStateStore;
use Drush\Commands\DrushCommands;

final class T4ChatbotCommands extends DrushCommands {

  public function __construct(
    private readonly EntityTypeManagerInterface $entityTypeManager,
    private readonly LanguageManagerInterface $languageManager,
    private readonly IngestionService $ingestion,
    private readonly SyncStateStore $syncState,
    private readonly Connection $database,
  ) {
    parent::__construct();
  }

  /**
   * Reindex all published job_position translations into the RAG sidecar.
   *
   * @command t4cb:reindex
   * @option force Re-ingest even when content_hash matches.
   * @aliases t4cbri
   * @usage drush t4cb:reindex
   *   Index changed nodes only.
   * @usage drush t4cb:reindex --force
   *   Re-index everything regardless of hash.
   */
  public function reindex(array $options = ['force' => FALSE]): void {
    $force = (bool) $options['force'];
    $storage = $this->entityTypeManager->getStorage('node');
    $nids = $storage->getQuery()
      ->condition('type', 'job_position')
      ->condition('status', 1)
      ->accessCheck(FALSE)
      ->execute();
    $ok = 0;
    $skipped = 0;
    $failed = 0;
    foreach ($nids as $nid) {
      $node = $storage->load($nid);
      if ($node === NULL) {
        $skipped++;
        continue;
      }
      foreach ($node->getTranslationLanguages() as $language) {
        $lang = $language->getId();
        try {
          $this->ingestion->upsert((int) $nid, $lang, $force);
          $ok++;
        }
        catch (\Throwable $e) {
          // Keep going through the rest — one bad node shouldn't abort
          // a 228-node reindex. The error is logged via the t4_chatbot
          // channel; the caller can re-run after fixing the root cause.
          $failed++;
          $this->logger()->error('reindex failed nid=@nid lang=@lang err=@err', [
            '@nid' => $nid, '@lang' => $lang, '@err' => $e->getMessage(),
          ]);
        }
      }
    }
    $this->output()->writeln("Reindex complete: ok={$ok} failed={$failed} skipped={$skipped}");
  }

  /**
   * Remove every (nid,lang) currently tracked in sync_state from the index.
   *
   * @command t4cb:purge
   * @aliases t4cbp
   */
  public function purge(): void {
    // Reach into the key_value table directly because Drupal core's
    // KeyValueStore has no "list keys" API.
    $rows = $this->database->select('key_value', 'kv')
      ->fields('kv', ['name'])
      ->condition('collection', 't4_chatbot.sync_state')
      ->execute()
      ->fetchCol();
    $count = 0;
    foreach ($rows as $name) {
      [$nid, $lang] = explode(':', $name, 2);
      $this->ingestion->delete((int) $nid, $lang);
      $count++;
    }
    $this->output()->writeln("Purged {$count} translations.");
  }

}
