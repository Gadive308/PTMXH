import type { components } from './schema'

export type Schemas = components['schemas']

// Response models
export type HealthResponse = Schemas['HealthResponse']
export type ChatResponse = Schemas['ChatResponse']
export type ResetResponse = Schemas['ResetResponse']
export type AnalyticsResponse = Schemas['AnalyticsResponse']
export type NodeAnalyticsResponse = Schemas['NodeAnalyticsResponse']
export type NodePortraitResponse = Schemas['NodePortraitResponse']
export type PortraitOverviewResponse = Schemas['PortraitOverviewResponse']
export type PortraitIdentity = Schemas['PortraitIdentity']
export type PortraitMetrics = Schemas['PortraitMetrics']
export type PortraitRelationship = Schemas['PortraitRelationship']
export type PortraitGroup = Schemas['PortraitGroup']
export type PortraitPath = Schemas['PortraitPath']
export type PortraitCommunity = Schemas['PortraitCommunity']
export type PortraitTimelineEvent = Schemas['PortraitTimelineEvent']
export type PortraitDataQuality = Schemas['PortraitDataQuality']
export type EntitySearchResponse = Schemas['EntitySearchResponse']
export type NeighborsResponse = Schemas['NeighborsResponse']
export type GraphEvidenceResponse = Schemas['GraphEvidenceResponse']

// Chat
export type GroundedAnswer = Schemas['GroundedAnswer']
export type AnswerCitation = Schemas['AnswerCitation']
export type AnswerClaim = Schemas['AnswerClaim']
export type AnswerCoverage = Schemas['AnswerCoverage']

// Graph
export type GraphView = Schemas['GraphView']
export type NodeRecord = Schemas['NodeRecord']
export type EdgeRecord = Schemas['EdgeRecord']
export type PathIds = Schemas['PathIds']
export type PathEvidence = Schemas['PathEvidence']
export type ExplorerRelationship = Schemas['ExplorerRelationship']

// Evidence
export type EvidenceItem = Schemas['EvidenceItem']
export type EvidenceReference = Schemas['EvidenceReference']
export type EvidenceIssue = Schemas['EvidenceIssue']
export type EdgeEvidence = Schemas['EdgeEvidence']
export type Provenance = Schemas['Provenance']
export type TemporalAssessment = Schemas['TemporalAssessment']

// Analytics
export type NodeMetric = Schemas['NodeMetric']
export type PageRankEntry = Schemas['PageRankEntry']
export type DegreeEntry = Schemas['DegreeEntry']
export type CommunityMetric = Schemas['CommunityMetric']
export type StructuralMetrics = Schemas['StructuralMetrics']
export type SmallWorldMetric = Schemas['SmallWorldMetric']
export type ShortestPath = Schemas['ShortestPath']

// Requests
export type ChatRequest = Schemas['ChatRequest']
export type SessionRequest = Schemas['SessionRequest']
export type ValidationError = Schemas['ValidationError']
