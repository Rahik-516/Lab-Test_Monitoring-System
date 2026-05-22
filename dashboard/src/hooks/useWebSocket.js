/**
 * WebSocket hook for real-time dashboard updates.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import config from "../../config.js";

/**
 * Maintain a resilient WebSocket connection with automatic reconnect.
 * @param {string} url - WebSocket URL.
 * @param {(payload: any) => void} onMessage - Message handler.
 * @returns {{ connected: boolean }} Connection state.
 */
export function useWebSocket(url, onMessage) {
    const [connected, setConnected] = useState(false);
    const socketRef = useRef(null);
    const reconnectRef = useRef(null);
    const connectRef = useRef(null);

    /**
     * Clear any pending reconnect timer.
     */
    const clearReconnect = useCallback(() => {
        if (reconnectRef.current) {
            clearTimeout(reconnectRef.current);
            reconnectRef.current = null;
        }
    }, []);

    /**
     * Schedule a reconnect attempt after a fixed delay.
     */
    const scheduleReconnect = useCallback(() => {
        clearReconnect();
        reconnectRef.current = setTimeout(() => {
            if (connectRef.current) {
                connectRef.current();
            }
        }, config.WS_RECONNECT_DELAY_MS);
    }, [clearReconnect]);

    /**
     * Establish a new WebSocket connection.
     */
    const connect = useCallback(() => {
        clearReconnect();
        if (socketRef.current) {
            socketRef.current.close();
        }

        const socket = new WebSocket(url);
        socketRef.current = socket;

        socket.onopen = () => {
            setConnected(true);
        };

        socket.onmessage = (event) => {
            try {
                const parsed = JSON.parse(event.data);
                onMessage(parsed);
            } catch (error) {
                console.error("Failed to parse WebSocket message", error);
            }
        };

        socket.onclose = () => {
            setConnected(false);
            scheduleReconnect();
        };

        socket.onerror = () => {
            setConnected(false);
            socket.close();
        };
    }, [clearReconnect, onMessage, scheduleReconnect, url]);

    useEffect(() => {
        connectRef.current = connect;
    }, [connect]);

    useEffect(() => {
        connect();
        return () => {
            clearReconnect();
            if (socketRef.current) {
                socketRef.current.close();
            }
        };
    }, [connect, clearReconnect]);

    return { connected };
}
