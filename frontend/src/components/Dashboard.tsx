"use client";

import React, { useState, useEffect } from "react";
import {
    BarChart3,
    TrendingUp,
    Newspaper,
    Smile,
    ShieldAlert,
    Briefcase,
    History,
    LayoutDashboard,
    AlertCircle,
    Database
} from "lucide-react";
import { SymbolInput } from "@/components/SymbolInput";
import { AgentCard, AgentStatus } from "@/components/AgentCard";
import { ApprovalInterface } from "@/components/ApprovalInterface";
import { RecommendationView } from "@/components/RecommendationView";
import { AuditTrail } from "@/components/AuditTrail";
import { IngestModal } from "@/components/IngestModal";
import { startAnalysis, submitApproval } from "@/lib/api";
import { useAnalysisState } from "@/lib/hooks";
import { cn } from "@/lib/utils";

export default function Dashboard() {
    const [threadId, setThreadId] = useState<string | null>(null);
    const [isStarting, setIsStarting] = useState(false);
    const [isSubmittingApproval, setIsSubmittingApproval] = useState(false);
    const [isIngestModalOpen, setIsIngestModalOpen] = useState(false);
    const { state, isError, mutate } = useAnalysisState(threadId);

    const handleAnalyze = async (symbol: string) => {
        setIsStarting(true);
        setThreadId(null); // Reset for new analysis
        try {
            const response = await startAnalysis(symbol);
            setThreadId(response.thread_id);
        } catch (error) {
            console.error("Analysis failed to start:", error);
            alert("Failed to start analysis. Is the backend running?");
        } finally {
            setIsStarting(false);
        }
    };

    const handleHandleApproval = async (decision: "approved" | "rejected", notes: string) => {
        if (!threadId) return;
        setIsSubmittingApproval(true);
        try {
            await submitApproval(threadId, {
                decision,
                notes,
                approved_by: "Lead Trader", // Simulated
            });
            // SWR will poll for the final "completed" state
            mutate();
        } catch (error) {
            console.error("Approval submission failed:", error);
            alert("Failed to submit approval.");
        } finally {
            setIsSubmittingApproval(false);
        }
    };

    const getAgentStatus = (agentId: string): AgentStatus => {
        if (!state) return "idle";

        const outputs = state.agent_outputs || {};
        const agentOutput = outputs[agentId];

        if (agentOutput) {
            // Special case: if risk agent blocked the trade, show as error/warning
            if (agentId === "risk" && agentOutput.should_trade === false) {
                return "error";
            }
            return "completed";
        }

        // Special case for portfolio manager in approval state
        if (agentId === "portfolio" && state.workflow_status === "awaiting_approval") {
            return "completed";
        }

        if (state.workflow_status === "running") {
            const agent = agents.find(a => a.id === agentId);
            if (state.current_node === agent?.nodeId) {
                return "running";
            }
            return "idle";
        }

        if (state.workflow_status === "awaiting_approval" || state.workflow_status === "completed") {
            return "completed";
        }

        if (state.workflow_status === "failed" || state.workflow_status === "halted") {
            // If failure happened before this agent started, keep it idle, otherwise error
            return state.error_message?.toLowerCase().includes(agentId) ? "error" : "idle";
        }

        return "idle";
    };

    const agents = [
        {
            id: "news",
            nodeId: "news_analysis",
            name: "Market News Agent",
            description: "Analyzes real-time news, events, and institutional reports.",
            icon: Newspaper,
        },
        {
            id: "fundamental",
            nodeId: "fundamental_analysis",
            name: "Fundamental Agent",
            description: "Evaluates financial statements, ratios, and company health.",
            icon: BarChart3,
        },
        {
            id: "technical",
            nodeId: "technical_analysis",
            name: "Technical Agent",
            description: "Monitors price action, trends, and support/resistance levels.",
            icon: TrendingUp,
        },
        {
            id: "sentiment",
            nodeId: "sentiment_analysis",
            name: "Sentiment Agent",
            description: "Tracks social sentiment and retail investor flow.",
            icon: Smile,
        },
        {
            id: "risk",
            nodeId: "risk_assessment",
            name: "Risk Manager Agent",
            description: "Assesses volatility, drawdown risk, and position sizing.",
            icon: ShieldAlert,
        },
        {
            id: "portfolio",
            nodeId: "portfolio_manager",
            name: "Portfolio Manager",
            description: "Synthesizes all intelligence into a final trade decision.",
            icon: Briefcase,
        },
    ];

    const workflowStatus = state?.workflow_status || "idle";

    return (
        <div className="min-h-screen bg-background text-foreground font-sans selection:bg-google-blue/30 pb-24">
            {/* Header */}
            <nav className="border-b border-border-subtle bg-secondary/50 backdrop-blur-md sticky top-0 z-50">
                <div className="max-w-[1600px] mx-auto px-6 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-google-blue flex items-center justify-center shadow-lg shadow-google-blue/20">
                            <TrendingUp className="w-5 h-5 text-background" />
                        </div>
                        <h1 className="text-xl font-bold tracking-tight">Institutional <span className="text-google-blue">Trading Desk</span></h1>
                    </div>
                    <div className="hidden md:flex items-center gap-6 text-sm font-medium">
                        <a href="#" className="text-google-blue flex items-center gap-2 px-3 py-2 rounded-lg bg-google-blue/10">
                            <LayoutDashboard className="w-4 h-4" />
                            Monitor
                        </a>
                        <a href="#" className="text-muted hover:text-foreground transition-colors flex items-center gap-2 px-3 py-2">
                            <History className="w-4 h-4" />
                            History
                        </a>
                        <button
                            onClick={() => setIsIngestModalOpen(true)}
                            className="text-muted hover:text-google-blue transition-colors flex items-center gap-2 px-3 py-2 border border-transparent hover:border-google-blue/30 hover:bg-google-blue/5 rounded-lg"
                        >
                            <Database className="w-4 h-4" />
                            Ingest Knowledge
                        </button>
                    </div>
                    <div className="flex items-center gap-4">
                        <div className="px-3 py-1 rounded-full bg-surface border border-border-subtle text-xs font-mono flex items-center gap-2">
                            <div className={state?.workflow_status ? "w-2 h-2 rounded-full bg-google-green animate-pulse" : "w-2 h-2 rounded-full bg-google-red"} />
                            {state?.workflow_status ? "API Connected" : "Ready"}
                        </div>
                    </div>
                </div>
            </nav>

            <main className="max-w-[1600px] mx-auto px-6 py-12 flex flex-col gap-12">
                {/* Hero / Input Section */}
                <section className="flex flex-col items-center gap-6 text-center">
                    <h2 className="text-4xl md:text-5xl font-extrabold max-w-3xl leading-tight">
                        Multi-Agent Intelligence for <span className="text-transparent bg-clip-text bg-gradient-to-r from-google-blue via-google-green to-google-yellow">Modern Trading</span>
                    </h2>
                    <p className="text-muted text-lg max-w-2xl">
                        Execute professional-grade analysis in seconds using our swarm of specialized AI agents.
                    </p>
                    <div className="mt-4 w-full flex justify-center">
                        <SymbolInput onAnalyze={handleAnalyze} isLoading={isStarting || workflowStatus === "running"} />
                    </div>
                    {state?.symbol && (
                        <div className="flex items-center gap-4 text-sm font-mono mt-2 bg-secondary/50 px-4 py-2 rounded-full border border-border-subtle">
                            <span className="text-muted">Analyzing:</span>
                            <span className="text-google-blue font-bold text-lg">{state.symbol}</span>
                            <span className="text-muted">|</span>
                            <span className="text-muted">Status:</span>
                            <span className={cn(
                                "capitalize font-bold",
                                workflowStatus === "completed" ? "text-google-green" :
                                    workflowStatus === "running" ? "text-google-blue" :
                                        workflowStatus === "awaiting_approval" ? "text-google-yellow" :
                                            workflowStatus === "halted" ? "text-google-red" : "text-muted"
                            )}>{workflowStatus.replace("_", " ")}</span>
                        </div>
                    )}
                </section>

                {/* Conditional Content: Output vs Agents Grid */}
                {workflowStatus === "awaiting_approval" ? (
                    <div className="flex flex-col gap-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
                        <ApprovalInterface
                            recommendation={{
                                action: state?.recommendation?.action || 'HOLD',
                                symbol: state?.symbol || 'UNKNOWN',
                                confidence: state?.recommendation?.confidence || 0,
                                entry_price: state?.recommendation?.entry_price || undefined,
                                target_price: state?.recommendation?.target_price || undefined,
                                stop_loss: state?.recommendation?.stop_loss || undefined,
                                position_size: state?.recommendation?.position_size || 0,
                                rationale: state?.recommendation?.rationale || 'No rationale provided.',
                            }}
                            onApprove={(notes) => handleHandleApproval("approved", notes)}
                            onReject={(notes) => handleHandleApproval("rejected", notes)}
                            isLoading={isSubmittingApproval}
                        />
                        <section className="flex flex-col gap-6 mt-8 opacity-60">
                            <div className="flex items-center justify-between">
                                <h3 className="text-xl font-bold">Analysis Swarm (Reviewing Results)</h3>
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                                {agents.map((agent) => (
                                    <AgentCard
                                        key={agent.id}
                                        name={agent.name}
                                        description={agent.description}
                                        icon={agent.icon}
                                        status={getAgentStatus(agent.id)}
                                        confidence={state?.agent_outputs?.[agent.id]?.confidence?.score}
                                        error={agent.id === "risk" && state?.agent_outputs?.risk?.should_trade === false ? state.agent_outputs.risk.block_reason : undefined}
                                        lastUpdate={state?.current_node === `${agent.id}_analysis` || state?.current_node === agent.id ? "Processing..." : undefined}
                                    />
                                ))}
                            </div>
                        </section>

                        <div className="mt-12 max-w-2xl mx-auto w-full">
                            <AuditTrail messages={state?.messages || []} />
                        </div>
                    </div>
                ) : workflowStatus === "completed" && state?.recommendation ? (
                    <div className="flex flex-col gap-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
                        <RecommendationView recommendation={{
                            ...state.recommendation,
                            symbol: state.symbol
                        }} />
                        <div className="flex justify-center">
                            <button
                                onClick={() => setThreadId(null)}
                                className="text-google-blue hover:underline text-sm font-bold flex items-center gap-2"
                            >
                                Start New Analysis
                            </button>
                        </div>
                    </div>
                ) : (
                    <section className="flex flex-col gap-6">
                        <div className="flex items-center justify-between">
                            <h3 className="text-2xl font-bold">Analysis Swarm</h3>
                            <div className="flex items-center gap-2">
                                <span className="text-sm text-muted">
                                    {workflowStatus === "running" ? "Agents collaborating in parallel..." : "Awaiting ticker input"}
                                </span>
                                {workflowStatus === "running" && <div className="w-2 h-2 rounded-full bg-google-blue animate-ping" />}
                            </div>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {agents.map((agent) => (
                                <AgentCard
                                    key={agent.id}
                                    name={agent.name}
                                    description={agent.description}
                                    icon={agent.icon}
                                    status={getAgentStatus(agent.id)}
                                    confidence={state?.agent_outputs?.[agent.id]?.confidence?.score}
                                    error={agent.id === "risk" && state?.agent_outputs?.risk?.should_trade === false ? state.agent_outputs.risk.block_reason : undefined}
                                    lastUpdate={state?.current_node === `${agent.id}_analysis` || state?.current_node === agent.id ? "Processing..." : undefined}
                                />
                            ))}
                        </div>

                        {state?.messages && state.messages.length > 0 && (
                            <div className="mt-12 max-w-2xl mx-auto w-full">
                                <AuditTrail messages={state.messages} />
                            </div>
                        )}
                    </section>
                )}

                {/* Error State */}
                {state?.error_message && (
                    <div className="p-4 rounded-xl bg-google-red/10 border border-google-red/30 text-google-red text-sm flex gap-3">
                        <AlertCircle className="w-5 h-5 shrink-0" />
                        <div>
                            <p className="font-bold">Workflow Conflict/Error:</p>
                            <p className="whitespace-pre-wrap">{state.error_message}</p>
                        </div>
                    </div>
                )}
            </main>

            <IngestModal
                isOpen={isIngestModalOpen}
                onClose={() => setIsIngestModalOpen(false)}
            />
        </div>
    );
}
