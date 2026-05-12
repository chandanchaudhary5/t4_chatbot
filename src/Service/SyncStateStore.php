<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Service;

use Drupal\Core\KeyValueStore\KeyValueFactoryInterface;

final class SyncStateStore {

  private const COLLECTION = 't4_chatbot.sync_state';

  public function __construct(
    private readonly KeyValueFactoryInterface $keyValueFactory,
  ) {}

  private function k(int $nodeId, string $lang): string {
    return $nodeId . ':' . $lang;
  }

  public function getHash(int $nodeId, string $lang): ?string {
    $val = $this->keyValueFactory->get(self::COLLECTION)->get($this->k($nodeId, $lang));
    return $val === FALSE ? NULL : $val;
  }

  public function setHash(int $nodeId, string $lang, string $hash): void {
    $this->keyValueFactory->get(self::COLLECTION)->set($this->k($nodeId, $lang), $hash);
  }

  public function clear(int $nodeId, string $lang): void {
    $this->keyValueFactory->get(self::COLLECTION)->delete($this->k($nodeId, $lang));
  }

}
