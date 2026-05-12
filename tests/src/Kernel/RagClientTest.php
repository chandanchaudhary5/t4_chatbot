<?php

declare(strict_types=1);

namespace Drupal\Tests\t4_chatbot\Kernel;

use Drupal\KernelTests\KernelTestBase;
use Drupal\t4_chatbot\Service\RagClient;
use GuzzleHttp\Client;
use GuzzleHttp\Handler\MockHandler;
use GuzzleHttp\HandlerStack;
use GuzzleHttp\Psr7\Response;

/**
 * @coversDefaultClass \Drupal\t4_chatbot\Service\RagClient
 * @group t4_chatbot
 */
final class RagClientTest extends KernelTestBase {

  protected static $modules = ['t4_chatbot'];

  public function testQueryReturnsParsedResponse(): void {
    $mock = new MockHandler([
      new Response(200, [], json_encode([
        'answer' => 'Closes June 1.',
        'fallback' => FALSE,
        'sources' => [
          ['node_id' => 1, 'title' => 'T', 'url' => '/u', 'score' => 0.8],
        ],
      ])),
    ]);
    $http = new Client(['handler' => HandlerStack::create($mock)]);
    $client = new RagClient($http, 'http://localhost:8001', 30, 120);

    $r = $client->query('When does it close?', 'en');
    $this->assertSame('Closes June 1.', $r['answer']);
    $this->assertFalse($r['fallback']);
    $this->assertSame(1, $r['sources'][0]['node_id']);
  }

  public function testQueryReturnsFallbackOnTransportError(): void {
    $mock = new MockHandler([
      new \GuzzleHttp\Exception\ConnectException(
        'connection refused',
        new \GuzzleHttp\Psr7\Request('POST', 'http://localhost:8001/query')
      ),
    ]);
    $http = new Client(['handler' => HandlerStack::create($mock)]);
    $client = new RagClient($http, 'http://localhost:8001', 30, 120);

    $r = $client->query('q', 'en');
    $this->assertTrue($r['fallback']);
    $this->assertStringContainsString('support@gov.nu.ca', $r['answer']);
    $this->assertSame([], $r['sources']);
  }

  public function testIngestPostsExpectedPayload(): void {
    $captured = [];
    $mock = new MockHandler([
      new Response(200, [], json_encode([
        'node_id' => 1, 'lang' => 'en', 'chunks_indexed' => 3,
      ])),
    ]);
    $stack = HandlerStack::create($mock);
    $stack->push(function ($handler) use (&$captured) {
      return function ($request, $options) use ($handler, &$captured) {
        $captured['method'] = $request->getMethod();
        $captured['path']   = $request->getUri()->getPath();
        $captured['body']   = (string) $request->getBody();
        return $handler($request, $options);
      };
    });
    $http = new Client(['handler' => $stack]);
    $client = new RagClient($http, 'http://localhost:8001', 30, 120);

    $payload = [
      'node_id' => 1, 'lang' => 'en', 'title' => 'T', 'url' => '/u',
      'content_hash' => 'h', 'fields_text' => 'x', 'attachments' => [],
    ];
    $n = $client->ingest($payload);

    $this->assertSame(3, $n);
    $this->assertSame('POST', $captured['method']);
    $this->assertSame('/ingest', $captured['path']);
    $decoded = json_decode($captured['body'], TRUE);
    $this->assertSame(1, $decoded['node_id']);
  }

  public function testDelete(): void {
    $captured = [];
    $mock = new MockHandler([new Response(204)]);
    $stack = HandlerStack::create($mock);
    $stack->push(function ($handler) use (&$captured) {
      return function ($request, $options) use ($handler, &$captured) {
        $captured['method'] = $request->getMethod();
        $captured['path']   = $request->getUri()->getPath();
        return $handler($request, $options);
      };
    });
    $http = new Client(['handler' => $stack]);
    $client = new RagClient($http, 'http://localhost:8001', 30, 120);

    $client->delete(42, 'fr');
    $this->assertSame('DELETE', $captured['method']);
    $this->assertSame('/ingest/42/fr', $captured['path']);
  }

}
