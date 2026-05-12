<?php

declare(strict_types=1);

namespace Drupal\t4_chatbot\Controller;

use Drupal\Core\Controller\ControllerBase;
use Drupal\t4_chatbot\Service\RagClient;
use Symfony\Component\DependencyInjection\ContainerInterface;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\HttpFoundation\Request;

final class ChatController extends ControllerBase {

  public function __construct(private readonly RagClient $rag) {}

  public static function create(ContainerInterface $container): self {
    return new self($container->get('t4_chatbot.rag_client'));
  }

  public function chat(Request $request): JsonResponse {
    $payload = json_decode((string) $request->getContent(), TRUE);
    $question = isset($payload['question']) ? (string) $payload['question'] : '';
    $lang = isset($payload['lang']) ? (string) $payload['lang'] : '';

    if ($question === '' || mb_strlen($question) > 1000) {
      return new JsonResponse(['error' => 'invalid_question'], 422);
    }
    if (!in_array($lang, ['en', 'fr'], TRUE)) {
      return new JsonResponse(['error' => 'invalid_lang'], 422);
    }

    $result = $this->rag->query($question, $lang);
    return new JsonResponse($result);
  }

}
