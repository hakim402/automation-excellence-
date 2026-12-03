import type { APIRoute } from "astro";
import { serveRobots } from "@automation-excellence/ui/site-seo";

export const GET: APIRoute = ({ site }) => serveRobots(site!);
