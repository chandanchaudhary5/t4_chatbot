<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Functional;

use Drupal\Tests\BrowserTestBase;

/**
 * @group t4_chatbot
 */
final class ChatBlockTest extends BrowserTestBase {

  protected static $modules = ['block', 't4_chatbot'];
  protected $defaultTheme = 'stark';

  public function testBlockRendersMountPoint(): void {
    $this->drupalPlaceBlock('t4_chatbot_chat');
    $this->drupalGet('<front>');
    $this->assertSession()->elementExists('css', 'div#t4-chatbot-root');
    $this->assertSession()->elementAttributeContains(
      'css', 'div#t4-chatbot-root', 'data-endpoint', '/api/t4cb/chat'
    );
  }

}
