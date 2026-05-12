<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Functional;

use Drupal\Tests\BrowserTestBase;

/**
 * @group t4_chatbot
 */
final class ChatRouteTest extends BrowserTestBase {

  protected static $modules = ['t4_chatbot'];
  protected $defaultTheme = 'stark';

  public function testChatRouteRequiresPermission(): void {
    $this->drupalGet('/api/t4cb/chat');
    // GET should be 405 (POST only) or 403; either way, not 200.
    $this->assertNotEquals(200, $this->getSession()->getStatusCode());
  }

  public function testChatRouteReturnsJsonForAuthorizedUser(): void {
    // Stub RagClient.
    $stub = new class {
      public function query(string $q, string $lang): array {
        return [
          'answer' => 'stub answer for "' . $q . '"',
          'fallback' => FALSE,
          'sources' => [
            ['node_id' => 1, 'title' => 'T', 'url' => '/u', 'score' => 0.9],
          ],
        ];
      }
      public function ingest(array $p): int { return 0; }
      public function delete(int $n, string $l): void {}
    };
    $this->container->set('t4_chatbot.rag_client', $stub);

    $user = $this->createUser(['use t4 chatbot']);
    $this->drupalLogin($user);

    $http = $this->getHttpClient();
    $response = $http->post($this->getAbsoluteUrl('/api/t4cb/chat'), [
      'headers' => ['Content-Type' => 'application/json'],
      'cookies' => $this->getSessionCookies(),
      'body'    => json_encode(['question' => 'when?', 'lang' => 'en']),
      'http_errors' => FALSE,
    ]);
    $this->assertSame(200, $response->getStatusCode());
    $body = json_decode((string) $response->getBody(), TRUE);
    $this->assertSame('stub answer for "when?"', $body['answer']);
    $this->assertFalse($body['fallback']);
    $this->assertSame(1, $body['sources'][0]['node_id']);
  }

  public function testChatRouteRejectsInvalidLang(): void {
    $user = $this->createUser(['use t4 chatbot']);
    $this->drupalLogin($user);
    $http = $this->getHttpClient();
    $response = $http->post($this->getAbsoluteUrl('/api/t4cb/chat'), [
      'headers' => ['Content-Type' => 'application/json'],
      'cookies' => $this->getSessionCookies(),
      'body'    => json_encode(['question' => 'q', 'lang' => 'xx']),
      'http_errors' => FALSE,
    ]);
    $this->assertSame(422, $response->getStatusCode());
  }

  public function testChatRouteRejectsLongQuestion(): void {
    $user = $this->createUser(['use t4 chatbot']);
    $this->drupalLogin($user);
    $http = $this->getHttpClient();
    $response = $http->post($this->getAbsoluteUrl('/api/t4cb/chat'), [
      'headers' => ['Content-Type' => 'application/json'],
      'cookies' => $this->getSessionCookies(),
      'body'    => json_encode(['question' => str_repeat('x', 1001), 'lang' => 'en']),
      'http_errors' => FALSE,
    ]);
    $this->assertSame(422, $response->getStatusCode());
  }

}
