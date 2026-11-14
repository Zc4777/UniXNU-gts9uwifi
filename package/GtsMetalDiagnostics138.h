#pragma once
// The official frontend's total includes harmless capability/priority notices.
// Its text and problem hook hold real problems; a missing selector independently
// fails qualification. A broken diagnostic view must not produce a pass.
static unsigned gtsMetalDiagnosticFailure138(const char *problem,unsigned realEvents,unsigned missing) {
 return (problem?(*problem?1u:0u):8u)|(realEvents?2u:0u)|(missing?4u:0u);
}
