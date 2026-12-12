import { useEffect, useRef, useState } from "react";
import { socketUrl } from "../services/api.js";

export function useRealtime(user, handlers) {
  const [live, setLive] = useState(false);
  const ref = useRef(handlers);
  ref.current = handlers;

  useEffect(() => {
    if (!user) return undefined;
    let socket, retry, ping, stopped = false, delay = 1000, lastSeen = 0;

    const connect = () => {
      clearTimeout(retry);
      socket = new WebSocket(socketUrl());
      lastSeen = Date.now();
      socket.onmessage = (message) => {
        lastSeen = Date.now();
        const event = JSON.parse(message.data);
        if (event.type === "connected") { delay = 1000; setLive(true); ref.current.onConnected(); }
        else if (event.type !== "pong") ref.current.onEvent(event);
      };
      socket.onclose = (e) => {
        setLive(false);
        if (stopped) return;
        if (e.code === 4401) { ref.current.onRejected(); delay = 15000; }
        retry = setTimeout(connect, delay);
        delay = Math.min(delay * 2, 15000);
      };
    };

    connect();
    ping = setInterval(() => {
      if (socket.readyState !== WebSocket.OPEN) return;
      if (Date.now() - lastSeen > 45000) socket.close();
      else socket.send("ping");
    }, 15000);

    return () => {
      stopped = true;
      clearTimeout(retry);
      clearInterval(ping);
      socket.close();
      setLive(false);
    };
  }, [user]);

  return live;
}
