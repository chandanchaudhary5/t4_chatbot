<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Kernel;

use Drupal\KernelTests\Core\Entity\EntityKernelTestBase;
use Drupal\node\Entity\Node;
use Drupal\node\Entity\NodeType;

/**
 * @group t4_chatbot
 */
final class IngestionServiceTest extends EntityKernelTestBase {

  protected static $modules = ['node', 'field', 'text', 'filter', 'file', 't4_chatbot'];

  protected function setUp(): void {
    parent::setUp();
    $this->installSchema('node', ['node_access']);
    $this->installConfig(['node', 'filter']);
    NodeType::create(['type' => 'job_position', 'name' => 'Job Position'])->save();
    \Drupal::entityTypeManager()->getStorage('field_storage_config')->create([
      'field_name' => 'jp_body', 'entity_type' => 'node', 'type' => 'text_long',
    ])->save();
    \Drupal::entityTypeManager()->getStorage('field_config')->create([
      'field_name' => 'jp_body', 'entity_type' => 'node',
      'bundle' => 'job_position', 'label' => 'Body',
    ])->save();
  }

  public function testUpsertCallsRagClientWhenHashChanges(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>v1</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();

    $rag = $this->createMock(\Drupal\t4_chatbot\Service\RagClient::class);
    $rag->expects($this->once())->method('ingest')->willReturn(3);
    $this->container->set('t4_chatbot.rag_client', $rag);

    $svc = \Drupal::service('t4_chatbot.ingestion');
    $svc->upsert((int) $node->id(), 'en');

    $state = \Drupal::service('t4_chatbot.sync_state');
    $this->assertNotNull($state->getHash((int) $node->id(), 'en'));
  }

  public function testUpsertSkipsWhenHashMatchesUnlessForced(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>same</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();

    $rag = $this->createMock(\Drupal\t4_chatbot\Service\RagClient::class);
    $rag->expects($this->once())->method('ingest')->willReturn(1);
    $this->container->set('t4_chatbot.rag_client', $rag);

    $svc = \Drupal::service('t4_chatbot.ingestion');
    $svc->upsert((int) $node->id(), 'en');  // first call → ingest
    $svc->upsert((int) $node->id(), 'en');  // second call → skipped (hash matches)
  }

  public function testForceUpsertReingestsEvenWhenHashMatches(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>same</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();

    $rag = $this->createMock(\Drupal\t4_chatbot\Service\RagClient::class);
    $rag->expects($this->exactly(2))->method('ingest')->willReturn(1);
    $this->container->set('t4_chatbot.rag_client', $rag);

    $svc = \Drupal::service('t4_chatbot.ingestion');
    $svc->upsert((int) $node->id(), 'en');
    $svc->upsert((int) $node->id(), 'en', force: TRUE);
  }

  public function testDeleteCallsRagClientAndClearsHash(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>x</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();

    $rag = $this->createMock(\Drupal\t4_chatbot\Service\RagClient::class);
    $rag->method('ingest')->willReturn(1);
    $rag->expects($this->once())->method('delete')->with((int) $node->id(), 'en');
    $this->container->set('t4_chatbot.rag_client', $rag);

    $svc = \Drupal::service('t4_chatbot.ingestion');
    $svc->upsert((int) $node->id(), 'en');
    $svc->delete((int) $node->id(), 'en');

    $state = \Drupal::service('t4_chatbot.sync_state');
    $this->assertNull($state->getHash((int) $node->id(), 'en'));
  }

}
