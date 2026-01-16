"use client";

import React, { useState } from "react";
import { X, Upload, FileText, Globe, Search, Loader2, CheckCircle2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { ingestDocument } from "@/lib/api";
import { cn } from "@/lib/utils";

interface IngestModalProps {
    isOpen: boolean;
    onClose: () => void;
}

export const IngestModal: React.FC<IngestModalProps> = ({ isOpen, onClose }) => {
    const [content, setContent] = useState("");
    const [symbol, setSymbol] = useState("");
    const [type, setType] = useState("news");
    const [source, setSource] = useState("");
    const [isIngesting, setIsIngesting] = useState(false);
    const [success, setSuccess] = useState(false);

    const handleIngest = async () => {
        if (!content || !source) return;

        setIsIngesting(true);
        try {
            await ingestDocument({
                content,
                document_type: type,
                symbol: symbol || undefined,
                source,
                metadata: { timestamp: new Date().toISOString() }
            });
            setSuccess(true);
            setTimeout(() => {
                setSuccess(false);
                onClose();
                // Reset form
                setContent("");
                setSymbol("");
                setSource("");
            }, 2000);
        } catch (error) {
            console.error("Ingestion failed", error);
            alert("Failed to ingest document. Please try again.");
        } finally {
            setIsIngesting(false);
        }
    };

    if (!isOpen) return null;

    return (
        <AnimatePresence>
            <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/80 backdrop-blur-sm">
                <motion.div
                    initial={{ opacity: 0, scale: 0.95, y: 20 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.95, y: 20 }}
                    className="glass border-border-subtle bg-surface w-full max-w-2xl rounded-3xl shadow-2xl overflow-hidden"
                >
                    <div className="p-6 border-b border-border-subtle flex items-center justify-between bg-secondary/30">
                        <div className="flex items-center gap-3">
                            <div className="p-2 rounded-xl bg-google-blue/10 text-google-blue">
                                <Upload className="w-5 h-5" />
                            </div>
                            <div>
                                <h2 className="text-xl font-bold">Knowledge Ingestion</h2>
                                <p className="text-xs text-muted font-mono uppercase tracking-widest mt-0.5">Add intelligence to RAG pipeline</p>
                            </div>
                        </div>
                        <button onClick={onClose} className="p-2 hover:bg-white/5 rounded-full transition-colors">
                            <X className="w-5 h-5" />
                        </button>
                    </div>

                    <div className="p-8 space-y-6">
                        {success ? (
                            <div className="flex flex-col items-center justify-center py-12 gap-4">
                                <motion.div
                                    initial={{ scale: 0 }}
                                    animate={{ scale: 1 }}
                                    className="p-4 rounded-full bg-google-green/10 text-google-green"
                                >
                                    <CheckCircle2 className="w-12 h-12" />
                                </motion.div>
                                <h3 className="text-lg font-bold">Protocol Ingested Successfully</h3>
                                <p className="text-muted text-sm text-center">The knowledge has been vectorized and added to the agent swarm's retrieval index.</p>
                            </div>
                        ) : (
                            <>
                                <div className="grid grid-cols-2 gap-4">
                                    <div className="flex flex-col gap-2">
                                        <label className="text-[10px] font-bold uppercase text-muted ml-1">Symbol (Optional)</label>
                                        <div className="relative">
                                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted/50" />
                                            <input
                                                type="text"
                                                value={symbol}
                                                onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                                                placeholder="e.g. AAPL"
                                                className="w-full bg-secondary/50 border border-border-subtle rounded-xl py-2.5 pl-10 pr-4 outline-none focus:border-google-blue text-sm transition-all"
                                            />
                                        </div>
                                    </div>
                                    <div className="flex flex-col gap-2">
                                        <label className="text-[10px] font-bold uppercase text-muted ml-1">Document Type</label>
                                        <select
                                            value={type}
                                            onChange={(e) => setType(e.target.value)}
                                            className="w-full bg-secondary/50 border border-border-subtle rounded-xl py-2.5 px-4 outline-none focus:border-google-blue text-sm appearance-none"
                                        >
                                            <option value="news">Market News</option>
                                            <option value="earnings">Earnings Report</option>
                                            <option value="research">Analyst Research</option>
                                            <option value="10k">SEC Filing (10-K)</option>
                                            <option value="insider">Insider Trade</option>
                                        </select>
                                    </div>
                                </div>

                                <div className="flex flex-col gap-2">
                                    <label className="text-[10px] font-bold uppercase text-muted ml-1">Source Reference</label>
                                    <div className="relative">
                                        <Globe className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted/50" />
                                        <input
                                            type="text"
                                            value={source}
                                            onChange={(e) => setSource(e.target.value)}
                                            placeholder="URL, Publication name, or Filing ID"
                                            className="w-full bg-secondary/50 border border-border-subtle rounded-xl py-2.5 pl-10 pr-4 outline-none focus:border-google-blue text-sm transition-all"
                                        />
                                    </div>
                                </div>

                                <div className="flex flex-col gap-2">
                                    <label className="text-[10px] font-bold uppercase text-muted ml-1">Document Content</label>
                                    <div className="relative">
                                        <FileText className="absolute left-4 top-4 w-4 h-4 text-muted/50" />
                                        <textarea
                                            value={content}
                                            onChange={(e) => setContent(e.target.value)}
                                            placeholder="Paste the full text of the document here for analysis..."
                                            className="w-full bg-secondary/50 border border-border-subtle rounded-3xl py-4 pl-12 pr-6 min-h-[200px] outline-none focus:border-google-blue text-sm transition-all resize-none"
                                        />
                                    </div>
                                </div>

                                <button
                                    onClick={handleIngest}
                                    disabled={isIngesting || !content || !source}
                                    className="w-full bg-google-blue text-background font-bold py-4 rounded-2xl hover:bg-blue-400 active:scale-95 transition-all shadow-lg shadow-google-blue/20 disabled:opacity-50 flex items-center justify-center gap-2"
                                >
                                    {isIngesting ? (
                                        <>
                                            <Loader2 className="w-5 h-5 animate-spin" />
                                            <span>VECTORIZING DATA...</span>
                                        </>
                                    ) : (
                                        <>
                                            <Upload className="w-5 h-5" />
                                            <span>INGEST TO SWARM KNOWLEDGE</span>
                                        </>
                                    )}
                                </button>
                            </>
                        )}
                    </div>
                </motion.div>
            </div>
        </AnimatePresence>
    );
};
