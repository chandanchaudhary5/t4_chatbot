<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Plugin\Block;

use Drupal\Core\Block\BlockBase;
use Drupal\Core\Language\LanguageManagerInterface;
use Drupal\Core\Plugin\ContainerFactoryPluginInterface;
use Symfony\Component\DependencyInjection\ContainerInterface;

/**
 * @Block(
 *   id = "t4_chatbot_chat",
 *   admin_label = @Translation("T4 Chatbot"),
 *   category = @Translation("Custom")
 * )
 */
final class ChatBlock extends BlockBase implements ContainerFactoryPluginInterface {

  public function __construct(
    array $configuration,
    string $plugin_id,
    array $plugin_definition,
    private readonly LanguageManagerInterface $languageManager,
  ) {
    parent::__construct($configuration, $plugin_id, $plugin_definition);
  }

  public static function create(ContainerInterface $container, array $configuration, $plugin_id, $plugin_definition): self {
    return new self($configuration, $plugin_id, $plugin_definition, $container->get('language_manager'));
  }

  public function build(): array {
    $lang = $this->languageManager->getCurrentLanguage()->getId();
    $lang = in_array($lang, ['en', 'fr'], TRUE) ? $lang : 'en';
    return [
      // Nested under a child key so #attributes don't bubble up to the
      // block wrapper (Drupal moves top-level #attributes onto the
      // outer <section> rendered by block.html.twig). The widget's
      // index.jsx looks for #t4-chatbot-root on the mount div itself.
      'mount' => [
        '#type' => 'html_tag',
        '#tag'  => 'div',
        '#attributes' => [
          'id' => 't4-chatbot-root',
          'data-endpoint' => '/api/t4cb/chat',
          'data-lang' => $lang,
        ],
      ],
      '#attached' => [
        'library' => ['t4_chatbot/widget'],
      ],
      '#cache' => ['contexts' => ['languages:language_interface']],
    ];
  }

}
