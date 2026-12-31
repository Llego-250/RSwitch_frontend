// Local stand-in for Mailpit: SMTP 1125, API 8125.
import { createServer as createHttpServer } from "node:http";
import { createServer as createSmtpServer } from "node:net";

const messages = [];

function store(raw, to) {
  const [head, ...body] = raw.split("\r\n\r\n");
  const headers = head.replace(/\r\n[ \t]+/g, " ");
  const subject = /^Subject: (.*)$/im.exec(headers)?.[1] ?? "";
  messages.unshift({
    ID: String(messages.length + 1),
    To: to.map((Address) => ({ Address })),
    Subject: decodeWords(subject),
    Snippet: body.join("\n").slice(0, 200),
  });
}

function decodeWords(text) {
  return text
    .replace(/\?=\s+=\?/g, "?==?")
    .replace(/=\?utf-8\?(b|q)\?(.*?)\?=/gi, (_, kind, value) =>
      kind.toLowerCase() === "b"
        ? Buffer.from(value, "base64").toString()
        : decodeURIComponent(
            value.replaceAll("_", " ").replaceAll("%", "%25").replaceAll("=", "%"),
          ),
    );
}

createSmtpServer((socket) => {
  let to = [];
  let data = null;
  let buffer = "";
  const reply = (line) => socket.write(`${line}\r\n`);
  reply("220 mail-catcher");
  socket.on("error", () => socket.destroy());
  socket.on("data", (chunk) => {
    buffer += chunk.toString("utf8");
    let end;
    while ((end = buffer.indexOf("\r\n")) >= 0) {
      const line = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      if (data !== null) {
        if (line === ".") {
          store(data.join("\r\n"), to);
          to = [];
          data = null;
          reply("250 OK");
        } else data.push(line.startsWith("..") ? line.slice(1) : line);
      } else if (/^RCPT TO:/i.test(line)) {
        to.push(/<(.*?)>/.exec(line)?.[1] ?? "");
        reply("250 OK");
      } else if (/^DATA/i.test(line)) {
        data = [];
        reply("354 End with .");
      } else if (/^QUIT/i.test(line)) {
        reply("221 Bye");
        socket.end();
      } else reply("250 OK");
    }
  });
}).listen(1125, "127.0.0.1");

createHttpServer((request, response) => {
  const url = new URL(request.url, "http://localhost");
  const query = url.searchParams.get("query") ?? "";
  const address = /^to:"?(.*?)"?$/.exec(query)?.[1];
  const found = address
    ? messages.filter((m) => m.To.some((to) => to.Address === address))
    : messages;
  response.setHeader("Content-Type", "application/json");
  if (url.pathname === "/api/v1/messages" || url.pathname === "/api/v1/search")
    response.end(JSON.stringify({ messages: found, total: found.length }));
  else {
    response.statusCode = 404;
    response.end("{}");
  }
}).listen(8125, "127.0.0.1");
