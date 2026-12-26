'use client';

import { useState, type CSSProperties } from 'react';
import {
  HStack,
  VStack,
  Layout,
  LayoutContent,
} from '@astryxdesign/core/Layout';
import { Heading, Text } from '@astryxdesign/core/Text';
import {
  ChatComposer,
  ChatComposerInput,
  ChatLayout,
  ChatMessage,
  ChatMessageBubble,
  ChatMessageList,
} from '@astryxdesign/core/Chat';
import { Avatar } from '@astryxdesign/core/Avatar';
import { Markdown } from '@astryxdesign/core/Markdown';

type Provider = 'local' | 'cloud';
type Message = {
  id: number;
  role: 'user' | 'assistant';
  content: string;
};

const pageStyle: CSSProperties = {
  height: '100%',
  width: '100%',
  minHeight: 0,
  overflow: 'hidden',
};

export default function AIChatConversationTemplate() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [provider, setProvider] = useState<Provider>('local');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function sendMessage(value: string) {
    const message = value.trim();

    if (!message || loading) return;

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: message,
    };

    setMessages((previous) => [...previous, userMessage]);
    setInput('');
    setLoading(true);
    setError('');

    try {
      const response = await fetch('http://127.0.0.1:8000/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message,
          provider,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Backend request failed');
      }

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: data.response || 'The agent returned an empty response.',
        },
      ]);
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : 'Unknown error';

      setError(errorMessage);

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: `**Request failed:** ${errorMessage}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <VStack style={pageStyle}>
      <Layout
        height="fill"
        content={
          <LayoutContent role="main" padding={0}>
            <VStack height="100%" gap={0}>
              <HStack
                padding={4}
                vAlign="center"
                justify="between"
                width="100%"
              >
                <VStack gap={1}>
                  <Heading level={2}>Hybrid AI Agent</Heading>
                  <Text type="supporting" color="secondary">
                    AI-powered workspace automation
                  </Text>
                </VStack>

                <select
                  aria-label="AI provider"
                  value={provider}
                  disabled={loading}
                  onChange={(event) =>
                    setProvider(event.target.value as Provider)
                  }
                  style={{
                    padding: '10px 14px',
                    borderRadius: '10px',
                    fontSize: '14px',
                  }}
                >
                  <option value="local">Local Ollama</option>
                  <option value="cloud">Cloud APInex</option>
                </select>
              </HStack>

              <ChatLayout
                density="spacious"
                style={{ flex: 1, minHeight: 0 }}
                composer={
                  <ChatComposer
                    value={input}
                    onChange={setInput}
                    onSubmit={sendMessage}
                    isDisabled={loading}
                    placeholder="Ask your AI agent to do something..."
                    input={<ChatComposerInput />}
                    status={
                      error
                        ? { type: 'error', message: error }
                        : undefined
                    }
                  />
                }
              >
                <ChatMessageList>
                  {messages.length === 0 && (
  <div className="chat-welcome">
    <div className="welcome-icon">✦</div>
    <h1>Your AI workspace</h1>
    <p>
      Automate tasks, analyze business data, and generate reports
      using your Hybrid AI Agent.
    </p>

    <div className="welcome-tasks">
      <div className="welcome-task">
        <span>▤</span>
        <strong>Analyze data</strong>
        <small>Explore CSV files and business metrics</small>
      </div>

      <div className="welcome-task">
        <span>▧</span>
        <strong>Generate reports</strong>
        <small>Create Excel reports with insights</small>
      </div>

      <div className="welcome-task">
        <span>⚡</span>
        <strong>Automate workflow</strong>
        <small>Run tasks through your AI agent</small>
      </div>
    </div>

    <small className="welcome-hint">
      Select your AI provider above and start a conversation.
    </small>
  </div>
)}

                  {messages.map((message) => (
                    <ChatMessage
                      key={message.id}
                      sender={message.role}
                      avatar={
                        message.role === 'assistant'
                          ? <Avatar name="AI Agent" size="md" />
                          : undefined
                      }
                    >
                      <ChatMessageBubble
                        variant={message.role === 'assistant' ? 'ghost' : undefined}
                      >
                        {message.role === 'assistant' ? (
                          <Markdown density="compact">
                            {message.content}
                          </Markdown>
                        ) : (
                          message.content
                        )}
                      </ChatMessageBubble>
                    </ChatMessage>
                  ))}

                  {loading && (
                    <ChatMessage
                      sender="assistant"
                      avatar={<Avatar name="AI Agent" size="md" />}
                    >
                      <ChatMessageBubble variant="ghost">
                        Agent is working...
                      </ChatMessageBubble>
                    </ChatMessage>
                  )}
                </ChatMessageList>
              </ChatLayout>
            </VStack>
          </LayoutContent>
        }
      />
    </VStack>
  );
}
