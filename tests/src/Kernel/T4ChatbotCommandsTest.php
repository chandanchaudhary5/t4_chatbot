<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Kernel;

use Drupal\KernelTests\Core\Entity\EntityKernelTestBase;
use Drupal\node\Entity\Node;
use Drupal\node\Entity\NodeType;
use Drupal\t4_chatbot\Commands\T4ChatbotCommands;
use Drupal\t4_chatbot\Service\IngestionService;

/**
 * @group t4_chatbot
 */
final class T4ChatbotCommandsTest extends EntityKernelTestBase {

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

  public function testReindexCallsUpsertForEachPublishedJobPosition(): void {
    Node::create([
      'type' => 'job_position', 'title' => 'A',
      'jp_body' => ['value' => 'x', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ])->save();
    Node::create([
      'type' => 'job_position', 'title' => 'B',
      'jp_body' => ['value' => 'y', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ])->save();
    Node::create([
      'type' => 'job_position', 'title' => 'unpublished',
      'jp_body' => ['value' => 'z', 'format' => 'basic_html'],
      'status' => 0, 'langcode' => 'en',
    ])->save();

    $ingestion = $this->createMock(IngestionService::class);
    $ingestion->expects($this->exactly(2))->method('upsert');
    $this->container->set('t4_chatbot.ingestion', $ingestion);

    $cmd = \Drupal::service('t4_chatbot.commands');
    $cmd->reindex(['force' => FALSE]);
  }

  public function testPurgeCallsDeleteForEveryTrackedNode(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => 'x', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();
    \Drupal::service('t4_chatbot.sync_state')->setHash((int) $node->id(), 'en', 'sha1:abc');

    $ingestion = $this->createMock(IngestionService::class);
    $ingestion->expects($this->once())->method('delete')->with((int) $node->id(), 'en');
    $this->container->set('t4_chatbot.ingestion', $ingestion);

    $cmd = \Drupal::service('t4_chatbot.commands');
    $cmd->purge();
  }

}
