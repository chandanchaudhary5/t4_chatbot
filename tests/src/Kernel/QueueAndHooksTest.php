<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Kernel;

use Drupal\KernelTests\Core\Entity\EntityKernelTestBase;
use Drupal\node\Entity\Node;
use Drupal\node\Entity\NodeType;
use Drupal\t4_chatbot\Service\IngestionService;

/**
 * @group t4_chatbot
 */
final class QueueAndHooksTest extends EntityKernelTestBase {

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

  public function testEntityInsertEnqueuesUpsert(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>x</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();

    $queue = \Drupal::queue('t4_chatbot_ingest');
    $this->assertSame(1, $queue->numberOfItems());
    $item = $queue->claimItem();
    $this->assertSame('upsert', $item->data['op']);
    $this->assertSame((int) $node->id(), $item->data['node_id']);
    $this->assertSame('en', $item->data['lang']);
  }

  public function testEntityDeleteEnqueuesDelete(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>x</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();

    $queue = \Drupal::queue('t4_chatbot_ingest');
    // Drain the insert event so we can isolate the delete event.
    while ($queue->numberOfItems() > 0) {
      $queue->deleteItem($queue->claimItem());
    }

    $node->delete();
    $this->assertSame(1, $queue->numberOfItems());
    $item = $queue->claimItem();
    $this->assertSame('delete', $item->data['op']);
  }

  public function testQueueWorkerCallsIngestionServiceUpsert(): void {
    $ingestion = $this->createMock(IngestionService::class);
    $ingestion->expects($this->once())->method('upsert')->with(42, 'fr', FALSE);
    $this->container->set('t4_chatbot.ingestion', $ingestion);

    $worker = \Drupal::service('plugin.manager.queue_worker')
      ->createInstance('t4_chatbot_ingest');
    $worker->processItem(['op' => 'upsert', 'node_id' => 42, 'lang' => 'fr']);
  }

  public function testQueueWorkerCallsIngestionServiceDelete(): void {
    $ingestion = $this->createMock(IngestionService::class);
    $ingestion->expects($this->once())->method('delete')->with(42, 'fr');
    $this->container->set('t4_chatbot.ingestion', $ingestion);

    $worker = \Drupal::service('plugin.manager.queue_worker')
      ->createInstance('t4_chatbot_ingest');
    $worker->processItem(['op' => 'delete', 'node_id' => 42, 'lang' => 'fr']);
  }

  public function testNonJobPositionNodeDoesNotEnqueue(): void {
    NodeType::create(['type' => 'article', 'name' => 'Article'])->save();
    $article = Node::create([
      'type' => 'article', 'title' => 'News',
      'status' => 1, 'langcode' => 'en',
    ]);
    $article->save();
    $queue = \Drupal::queue('t4_chatbot_ingest');
    $this->assertSame(0, $queue->numberOfItems());
  }

}
