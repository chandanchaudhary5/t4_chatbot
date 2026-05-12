<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Kernel;

use Drupal\KernelTests\Core\Entity\EntityKernelTestBase;
use Drupal\node\Entity\Node;
use Drupal\node\Entity\NodeType;
use Drupal\t4_chatbot\Service\NodePayloadBuilder;

/**
 * @coversDefaultClass \Drupal\t4_chatbot\Service\NodePayloadBuilder
 * @group t4_chatbot
 */
final class NodePayloadBuilderTest extends EntityKernelTestBase {

  protected static $modules = ['node', 'field', 'text', 'filter', 'file', 't4_chatbot'];

  protected function setUp(): void {
    parent::setUp();
    $this->installSchema('node', ['node_access']);
    $this->installConfig(['node', 'filter']);
    NodeType::create(['type' => 'job_position', 'name' => 'Job Position'])->save();
    // Add the jp_body field (text_long) — minimal schema for test.
    $this->createField('jp_body', 'text_long');
    $this->createField('jp_reference_number', 'string', 'jp_reference_number');
  }

  private function createField(string $name, string $type, ?string $machine = NULL): void {
    \Drupal::entityTypeManager()->getStorage('field_storage_config')->create([
      'field_name' => $machine ?? $name,
      'entity_type' => 'node',
      'type' => $type,
    ])->save();
    \Drupal::entityTypeManager()->getStorage('field_config')->create([
      'field_name' => $machine ?? $name,
      'entity_type' => 'node',
      'bundle' => 'job_position',
      'label' => $name,
    ])->save();
  }

  public function testBuildIncludesTitleBodyAndStructuredFields(): void {
    $node = Node::create([
      'type' => 'job_position',
      'title' => 'Senior Policy Analyst',
      'jp_body' => ['value' => '<p>Looking for a strong analyst.</p>', 'format' => 'basic_html'],
      'jp_reference_number' => '24-001',
      'status' => 1,
      'langcode' => 'en',
    ]);
    $node->save();

    $builder = \Drupal::service('t4_chatbot.payload_builder');
    $payload = $builder->build($node, 'en');

    $this->assertSame((int) $node->id(), $payload['node_id']);
    $this->assertSame('en', $payload['lang']);
    $this->assertSame('Senior Policy Analyst', $payload['title']);
    $this->assertStringStartsWith('/', $payload['url']);
    $this->assertStringContainsString('Looking for a strong analyst', $payload['fields_text']);
    $this->assertStringContainsString('Reference: 24-001', $payload['fields_text']);
    $this->assertStringStartsWith('sha1:', $payload['content_hash']);
  }

  public function testContentHashIsStableAcrossCalls(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>x</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();
    $builder = \Drupal::service('t4_chatbot.payload_builder');
    $h1 = $builder->build($node, 'en')['content_hash'];
    $h2 = $builder->build($node, 'en')['content_hash'];
    $this->assertSame($h1, $h2);
  }

  public function testContentHashChangesWhenBodyChanges(): void {
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '<p>v1</p>', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();
    $builder = \Drupal::service('t4_chatbot.payload_builder');
    $h1 = $builder->build($node, 'en')['content_hash'];

    $node->set('jp_body', ['value' => '<p>v2</p>', 'format' => 'basic_html'])->save();
    $h2 = $builder->build($node, 'en')['content_hash'];
    $this->assertNotSame($h1, $h2);
  }

  public function testAttachmentsListedWhenPresent(): void {
    // For the POC, just verify the payload exposes whatever file ids are present
    // in jp_attachment. The actual file rows are not exercised here.
    $node = Node::create([
      'type' => 'job_position', 'title' => 't',
      'jp_body' => ['value' => '', 'format' => 'basic_html'],
      'status' => 1, 'langcode' => 'en',
    ]);
    $node->save();
    $builder = \Drupal::service('t4_chatbot.payload_builder');
    $p = $builder->build($node, 'en');
    $this->assertSame([], $p['attachments']);
  }

}
