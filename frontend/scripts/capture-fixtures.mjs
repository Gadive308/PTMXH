#!/usr/bin/env node
/**
 * Generate trimmed frontend test fixtures from the backend's analysis results.
 *
 * Usage:  node scripts/capture-fixtures.mjs
 *
 * Reads ../results/network_analysis.json and ../results/node_metrics.json and
 * writes trimmed, schema-compatible fixtures under src/test/fixtures/. The
 * backend must have produced these files (Phase 6 artifacts). Trimming keeps
 * the committed fixtures small; scalar fields are preserved as-is.
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const outDir = join(root, 'src', 'test', 'fixtures')
mkdirSync(outDir, { recursive: true })

function readJson(rel) {
  return JSON.parse(readFileSync(join(root, rel), 'utf-8').replace(/^\uFEFF/, ''))
}

function slice(value, n) {
  if (Array.isArray(value)) return value.slice(0, n)
  return value
}

// --- Analytics summary ---
const summary = readJson('../results/network_analysis.json')
const structural = summary.structural_metrics ?? {}
const smallWorld = structural.small_world ?? {}

const analytics = {
  ...summary,
  component_sizes: slice(summary.component_sizes, 20),
  community_sizes: slice(summary.community_sizes, 20),
  top_degree_neo4j: slice(summary.top_degree_neo4j, 10),
  top_pagerank: slice(summary.top_pagerank, 10),
  top_pagerank_person: slice(summary.top_pagerank_person, 10),
  top_pagerank_organization: slice(summary.top_pagerank_organization, 10),
  example_path: slice(summary.example_path, 15),
  structural_metrics: {
    ...structural,
    max_core_nodes: slice(structural.max_core_nodes, 10),
    communities: slice(structural.communities, 10),
    small_world: smallWorld
      ? { ...smallWorld, reference_results: slice(smallWorld.reference_results, 5) }
      : smallWorld,
  },
}
writeFileSync(join(outDir, 'analytics.json'), JSON.stringify(analytics, null, 2))

// --- Node metrics ---
const nodes = readJson('../results/node_metrics.json')
const nodeAnalytics = {
  snapshot: nodes.snapshot,
  nodes: slice(nodes.nodes, 50),
}
writeFileSync(join(outDir, 'node-analytics.json'), JSON.stringify(nodeAnalytics, null, 2))

console.log('Wrote fixtures to src/test/fixtures/')
