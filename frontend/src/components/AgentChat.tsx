import { useState, useEffect } from 'react';
import {
  Bot,
  User,
  Send,
  Sparkles,
  Calculator,
  Search,
  Package,
  Wrench,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  AlertCircle,
  Copy,
  Check,
  ArrowRight,
  Clock,
  Layers
} from 'lucide-react';
import {
  chatWithAgent,
  listAgentTools,
  AgentResponse,
  AgentToolInfo,
  ToolExecutionRecord
} from '../services/api';

interface ChatMessage {
  id: string;
  sender: 'user' | 'agent';
  text: string;
  timestamp: string;
  toolCalls?: ToolExecutionRecord[];
  stepsCount?: number;
  model?: string;
}

const AGENT_PROMPTS = [
  { label: "Order Status", text: "Where is my order ORD-1001 and is it eligible for return?" },
  { label: "Return Policy", text: "What is the return window and how are return shipping fees handled?" },
  { label: "Multi-Tool Reasoning", text: "What will be my refund for ORD-1001 if we deduct a $5 return shipping fee?" },
  { label: "Non-Refundable Check", text: "Can my order ORD-1004 with the engraved pendant be returned?" },
  { label: "Math Calculation", text: "Calculate 199.99 * 0.85 for a 15% VIP discount" },
  { label: "Direct Greeting", text: "Hello! What tasks can you assist me with?" }
];

export function AgentChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      sender: 'agent',
      text: "Hello! I am **Nexus**, your intelligent e-commerce assistant powered by LangGraph.\n\nI can automatically select and execute tools to search policies (`document_search`), look up customer orders (`order_lookup`), or perform mathematical calculations (`calculator`). How may I assist you today?",
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [toolsList, setToolsList] = useState<AgentToolInfo[]>([]);
  const [showToolsDrawer, setShowToolsDrawer] = useState(false);
  const [expandedTools, setExpandedTools] = useState<Record<string, boolean>>({});

  useEffect(() => {
    fetchTools();
  }, []);

  const fetchTools = async () => {
    try {
      const data = await listAgentTools();
      setToolsList(data.tools);
    } catch (err: any) {
      console.warn("Could not list agent tools:", err);
    }
  };

  const handleSendMessage = async (promptText?: string) => {
    const q = (promptText !== undefined ? promptText : input).trim();
    if (!q || loading) return;

    const userMessage: ChatMessage = {
      id: `usr_${Date.now()}`,
      sender: 'user',
      text: q,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);
    setError(null);

    try {
      const res: AgentResponse = await chatWithAgent(q);
      const agentMessage: ChatMessage = {
        id: `agt_${Date.now()}`,
        sender: 'agent',
        text: res.answer,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        toolCalls: res.tool_calls_executed,
        stepsCount: res.steps_count,
        model: res.model
      };

      setMessages(prev => [...prev, agentMessage]);
      // Auto-expand the newly executed tools
      if (res.tool_calls_executed.length > 0) {
        setExpandedTools(prev => ({ ...prev, [agentMessage.id]: true }));
      }
    } catch (err: any) {
      setError(err.message || "Failed to communicate with LangGraph agent.");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const toggleToolExpand = (msgId: string) => {
    setExpandedTools(prev => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  const renderToolIcon = (toolName: string) => {
    switch (toolName) {
      case 'document_search':
        return <Search className="w-3.5 h-3.5 text-blue-400" />;
      case 'calculator':
        return <Calculator className="w-3.5 h-3.5 text-amber-400" />;
      case 'order_lookup':
        return <Package className="w-3.5 h-3.5 text-purple-400" />;
      default:
        return <Wrench className="w-3.5 h-3.5 text-slate-400" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Agent Workflow & Tools Header Banner */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 shadow-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 via-indigo-600 to-purple-600 flex items-center justify-center text-white shadow-md shadow-brand-500/20">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-100">LangGraph Agent Orchestration</h3>
              <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-brand-500/10 border border-brand-500/30 text-brand-300">
                Single StateGraph
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Autonomous tool selection: Document Search, Order Lookup, Calculator, or Direct Response
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowToolsDrawer(!showToolsDrawer)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 border border-slate-700/60 transition"
          >
            <Wrench className="w-3.5 h-3.5 text-brand-400" />
            <span>Active Tools ({toolsList.length || 3})</span>
            {showToolsDrawer ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>
        </div>
      </div>

      {/* Tools Drawer */}
      {showToolsDrawer && (
        <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-4 shadow-inner grid grid-cols-1 md:grid-cols-3 gap-3 animate-fadeIn">
          {toolsList.map((tool) => (
            <div key={tool.name} className="bg-slate-900/90 border border-slate-800 rounded-lg p-3 space-y-1.5">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-200">
                {renderToolIcon(tool.name)}
                <code>{tool.name}</code>
              </div>
              <p className="text-[11px] text-slate-400 leading-tight">
                {tool.description}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Chat Messages Container */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 sm:p-6 shadow-2xl space-y-4 min-h-[420px] max-h-[600px] overflow-y-auto">
        {messages.map((msg) => {
          const isAgent = msg.sender === 'agent';
          const hasTools = (msg.toolCalls && msg.toolCalls.length > 0);
          const isToolsExpanded = expandedTools[msg.id] ?? false;

          return (
            <div
              key={msg.id}
              className={`flex gap-3 ${isAgent ? 'items-start' : 'items-start flex-row-reverse'}`}
            >
              {/* Avatar */}
              <div
                className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 mt-1 shadow-md ${
                  isAgent
                    ? 'bg-gradient-to-tr from-brand-600 to-indigo-600 text-white'
                    : 'bg-slate-800 text-slate-300 border border-slate-700'
                }`}
              >
                {isAgent ? <Bot className="w-4 h-4" /> : <User className="w-4 h-4" />}
              </div>

              {/* Message Bubble */}
              <div className={`space-y-2 max-w-[85%] sm:max-w-[75%]`}>
                <div
                  className={`p-4 rounded-2xl text-xs sm:text-sm leading-relaxed ${
                    isAgent
                      ? 'bg-slate-850 border border-slate-800 text-slate-200 shadow-md'
                      : 'bg-brand-600 text-white shadow-md rounded-tr-none'
                  }`}
                >
                  {/* Tool Execution Pills Header (if agent called tools) */}
                  {isAgent && hasTools && (
                    <div className="mb-3 pb-2 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[11px] text-slate-400 font-medium flex items-center gap-1">
                          <Layers className="w-3 h-3 text-brand-400" />
                          Tools Executed:
                        </span>
                        {msg.toolCalls!.map((tc, idx) => (
                          <span
                            key={idx}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-900 border border-slate-700 text-[11px] font-mono text-slate-300"
                          >
                            {renderToolIcon(tc.tool_name)}
                            {tc.tool_name}
                          </span>
                        ))}
                      </div>

                      <button
                        onClick={() => toggleToolExpand(msg.id)}
                        className="text-[11px] text-brand-400 hover:text-brand-300 flex items-center gap-1 transition"
                      >
                        <span>{isToolsExpanded ? "Hide Telemetry" : "View Telemetry"}</span>
                        {isToolsExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                      </button>
                    </div>
                  )}

                  {/* Message Text Content */}
                  <div className="whitespace-pre-line font-sans">
                    {msg.text}
                  </div>

                  {/* Expanded Tool Trace Telemetry */}
                  {isAgent && hasTools && isToolsExpanded && (
                    <div className="mt-3 pt-3 border-t border-slate-800 space-y-2 animate-fadeIn">
                      <div className="text-[11px] font-semibold text-slate-400 flex items-center gap-1">
                        <Wrench className="w-3 h-3 text-brand-400" />
                        Tool Invocation Outputs ({msg.toolCalls!.length})
                      </div>

                      {msg.toolCalls!.map((tc, idx) => (
                        <div
                          key={idx}
                          className="bg-slate-950/80 rounded-lg p-2.5 border border-slate-800/80 space-y-1 text-xs"
                        >
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="font-mono font-bold text-brand-300 flex items-center gap-1">
                              {renderToolIcon(tc.tool_name)} {tc.tool_name}
                            </span>
                          </div>
                          {tc.tool_output && (
                            <pre className="p-2 bg-slate-900/90 rounded text-[11px] text-slate-300 font-mono whitespace-pre-wrap max-h-36 overflow-y-auto border border-slate-800">
                              {tc.tool_output}
                            </pre>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Message Footer Info */}
                <div className={`flex items-center gap-2 text-[10px] text-slate-500 px-1 ${isAgent ? 'justify-start' : 'justify-end'}`}>
                  <span className="flex items-center gap-1">
                    <Clock className="w-2.5 h-2.5" />
                    {msg.timestamp}
                  </span>
                  {isAgent && (
                    <button
                      onClick={() => handleCopy(msg.text, msg.id)}
                      className="hover:text-slate-300 transition flex items-center gap-1"
                      title="Copy response"
                    >
                      {copiedId === msg.id ? <Check className="w-2.5 h-2.5 text-emerald-400" /> : <Copy className="w-2.5 h-2.5" />}
                      <span>{copiedId === msg.id ? "Copied" : "Copy"}</span>
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}

        {/* Loading Indicator */}
        {loading && (
          <div className="flex gap-3 items-center">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-brand-600 to-indigo-600 text-white flex items-center justify-center animate-pulse">
              <Bot className="w-4 h-4" />
            </div>
            <div className="bg-slate-850 border border-slate-800 rounded-2xl px-4 py-3 text-xs text-slate-300 flex items-center gap-2">
              <RefreshCw className="w-3.5 h-3.5 animate-spin text-brand-400" />
              <span>LangGraph Agent is reasoning and executing tools...</span>
            </div>
          </div>
        )}
      </div>

      {/* Error Notice */}
      {error && (
        <div className="p-4 bg-red-950/40 border border-red-800/50 rounded-xl flex items-start gap-3 text-red-300 text-xs">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-400 mt-0.5" />
          <div>
            <strong>Error: </strong> {error}
          </div>
        </div>
      )}

      {/* Quick Prompt Chips */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
        <span className="text-slate-500 whitespace-nowrap">Try:</span>
        {AGENT_PROMPTS.map((p, idx) => (
          <button
            key={idx}
            onClick={() => handleSendMessage(p.text)}
            disabled={loading}
            className="px-3 py-1.5 rounded-full bg-slate-900 hover:bg-slate-850 text-slate-300 hover:text-white border border-slate-800 whitespace-nowrap transition flex items-center gap-1 text-[11px]"
          >
            <span>{p.label}</span>
            <ArrowRight className="w-2.5 h-2.5 text-slate-500" />
          </button>
        ))}
      </div>

      {/* Query Input Box */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSendMessage();
        }}
        className="relative"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a policy question, check an order ID (e.g. ORD-1001), or request a calculation..."
          disabled={loading}
          className="w-full bg-slate-900/90 border border-slate-800 rounded-xl pl-4 pr-28 py-3.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500/50 focus:border-brand-500 transition shadow-lg"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="absolute right-2 top-2 bottom-2 px-4 bg-brand-600 hover:bg-brand-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold rounded-lg flex items-center gap-2 transition shadow-md shadow-brand-600/20"
        >
          {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
          <span>Send</span>
        </button>
      </form>
    </div>
  );
}
