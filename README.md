# Chess Laboratory

A remote MCP server that analyzes PGN chess games with the official Stockfish 19 engine.

## What it returns
- Best move and move played for every ply
- Evaluation before and after each move, from the moving player's perspective
- Centipawn loss and move classification
- Average centipawn loss and a custom estimated accuracy

**Accuracy note:** the percentage is a simple training estimate derived from average centipawn loss. It is not the official Chess.com or Lichess accuracy formula.

## Engine and license
The container downloads the official Stockfish 19 universal Linux x86-64 release and included NNUE network at build time. Stockfish is distributed under GPL-3.0. See https://github.com/official-stockfish/Stockfish and https://github.com/official-stockfish/Stockfish/blob/master/Copying.txt.

## Deploy on Render
1. Create a Render Web Service from this GitHub repository.
2. Select the Docker runtime (Render detects the Dockerfile).
3. Add environment variable \`MCP_API_TOKEN\` with a long, randomly generated secret. Keep it private; do not commit it to GitHub.
4. Set health check path to \`/healthz\` if it is not filled automatically.
5. Deploy and wait for the build to finish.

The service uses the port supplied by Render. Free services may sleep when idle and take time to wake.

## Claude custom connector
After deployment, add a custom remote connector in Claude:
- MCP URL: \`https://YOUR-SERVICE.onrender.com/mcp\`
- Request header: \`Authorization: Bearer YOUR_MCP_API_TOKEN\`

Keep the token private. Do not paste it into a public chat or commit it to this repository.

## MCP tool
\`analyze_chess_game(pgn: str, depth: int = 15)\`

Depth is limited to 8–20. PGN input is limited to 25,000 characters and 160 plies per game.

## Local container run
\`\`\`bash
docker build -t chess-laboratory .
docker run --rm -p 10000:10000 -e MCP_API_TOKEN='replace-with-a-long-secret' chess-laboratory
\`\`\`
Health check: \`GET /healthz\`
MCP endpoint: \`/mcp\` (Streamable HTTP).
