<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Service;

use Drupal\Core\Entity\EntityTypeManagerInterface;
use Drupal\node\NodeInterface;

final class NodePayloadBuilder {

  /**
   * Fields rendered as a "context header" before the body.
   * Each tuple: [field machine name, label used in the header].
   */
  private const HEADER_FIELDS = [
    ['jp_reference_number', 'Reference'],
    ['jp_department',       'Department'],
    ['jp_community',        'Community'],
    ['jp_employer',         'Employer'],
    ['jp_salary',           'Salary'],
    ['jp_closing_date',     'Closing'],
    ['jp_employment_type',  'Employment Type'],
    ['jp_housing',          'Housing'],
    ['jp_union_status',     'Union Status'],
  ];

  public function __construct(
    private readonly EntityTypeManagerInterface $entityTypeManager,
  ) {}

  /**
   * @return array{node_id:int, lang:string, title:string, url:string,
   *                content_hash:string, fields_text:string,
   *                attachments:array<int,array{file_id:int,filename:string,url:string}>}
   */
  public function build(NodeInterface $node, string $lang): array {
    $translation = $node->hasTranslation($lang) ? $node->getTranslation($lang) : $node;

    $headerLines = [];
    foreach (self::HEADER_FIELDS as [$fieldName, $label]) {
      if (!$translation->hasField($fieldName) || $translation->get($fieldName)->isEmpty()) {
        continue;
      }
      $value = $this->fieldToText($translation, $fieldName);
      if ($value !== '') {
        $headerLines[] = "$label: $value";
      }
    }
    $header = implode("\n", $headerLines);

    $bodyHtml = $translation->hasField('jp_body') && !$translation->get('jp_body')->isEmpty()
      ? (string) $translation->get('jp_body')->value
      : '';
    $bodyText = $this->stripHtml($bodyHtml);

    $fieldsText = trim($header . "\n\n" . $bodyText);

    $attachments = [];
    if ($translation->hasField('jp_attachment') && !$translation->get('jp_attachment')->isEmpty()) {
      foreach ($translation->get('jp_attachment') as $item) {
        /** @var \Drupal\file\FileInterface|null $file */
        $file = $this->entityTypeManager->getStorage('file')->load($item->target_id);
        if ($file === NULL) {
          continue;
        }
        $attachments[] = [
          'file_id'  => (int) $file->id(),
          'filename' => (string) $file->getFilename(),
          'url'      => $file->createFileUrl(FALSE),
        ];
      }
    }

    $hash = sha1(
      $bodyText . '||' .
      $header . '||' .
      implode(',', array_map(fn($a) => $a['file_id'], $attachments))
    );

    return [
      'node_id'      => (int) $node->id(),
      'lang'         => $lang,
      'title'        => (string) $translation->label(),
      'url'          => $translation->toUrl()->toString(),
      'content_hash' => 'sha1:' . $hash,
      'fields_text'  => $fieldsText,
      'attachments'  => $attachments,
    ];
  }

  private function fieldToText($entity, string $fieldName): string {
    $field = $entity->get($fieldName);
    $parts = [];
    foreach ($field as $item) {
      if (isset($item->entity) && $item->entity !== NULL && method_exists($item->entity, 'label')) {
        $parts[] = (string) $item->entity->label();
      }
      elseif (isset($item->value)) {
        $parts[] = (string) $item->value;
      }
    }
    return implode(', ', array_filter($parts, fn($p) => $p !== ''));
  }

  private function stripHtml(string $html): string {
    if ($html === '') {
      return '';
    }
    // Decode entities, drop tags, collapse whitespace.
    $text = strip_tags($html);
    $text = html_entity_decode($text, ENT_QUOTES | ENT_HTML5, 'UTF-8');
    $text = preg_replace("/\r\n?/", "\n", $text);
    $text = preg_replace("/[ \t]+/", " ", $text);
    $text = preg_replace("/\n{3,}/", "\n\n", $text);
    return trim($text);
  }

}
