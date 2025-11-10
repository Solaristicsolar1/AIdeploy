import AWS from 'aws-sdk';

export class BedrockClient {
  constructor(region = 'us-west-2') {
    this.bedrock = new AWS.BedrockRuntime({
      region,
      // Credentials should be configured via AWS SDK (IAM roles, env vars, etc.)
    });
    this.modelId = 'anthropic.claude-3-sonnet-20240229-v1:0';
  }

  async summarizeAgentEvents(events) {
    const prompt = this.buildSummaryPrompt(events);
    
    try {
      const response = await this.bedrock.invokeModel({
        modelId: this.modelId,
        contentType: 'application/json',
        accept: 'application/json',
        body: JSON.stringify({
          anthropic_version: 'bedrock-2023-05-31',
          max_tokens: 1000,
          messages: [{
            role: 'user',
            content: prompt
          }]
        })
      }).promise();

      const result = JSON.parse(response.body.toString());
      return result.content[0].text;
      
    } catch (error) {
      console.error('Bedrock API error:', error);
      return 'Unable to generate summary at this time.';
    }
  }

  async generateInsights(agentData) {
    const prompt = this.buildInsightsPrompt(agentData);
    
    try {
      const response = await this.bedrock.invokeModel({
        modelId: this.modelId,
        contentType: 'application/json',
        accept: 'application/json',
        body: JSON.stringify({
          anthropic_version: 'bedrock-2023-05-31',
          max_tokens: 500,
          messages: [{
            role: 'user',
            content: prompt
          }]
        })
      }).promise();

      const result = JSON.parse(response.body.toString());
      return result.content[0].text;
      
    } catch (error) {
      console.error('Bedrock API error:', error);
      return 'Unable to generate insights at this time.';
    }
  }

  buildSummaryPrompt(events) {
    const eventList = events.map(e => 
      `${e.timestamp}: ${e.agent} - ${e.content}`
    ).join('\n');

    return `Analyze the following AI agent activity log and provide a concise summary of key events, patterns, and any notable issues:

${eventList}

Please provide:
1. A brief overview of agent activities
2. Any patterns or trends observed
3. Potential issues or concerns
4. Overall system health assessment

Keep the response conversational and under 200 words.`;
  }

  buildInsightsPrompt(agentData) {
    const agentStatus = agentData.map(agent => 
      `${agent.name}: ${agent.status} (CPU: ${agent.cpu}%, Memory: ${agent.memory}%)`
    ).join('\n');

    return `Based on the current AI agent status data, provide actionable insights:

${agentStatus}

Please analyze:
1. Resource utilization patterns
2. Performance bottlenecks
3. Recommended optimizations
4. Potential scaling needs

Keep the response practical and under 150 words.`;
  }
}

// Environment configuration
export const getBedrockConfig = () => {
  return {
    region: process.env.REACT_APP_AWS_REGION || 'us-west-2',
    modelId: process.env.REACT_APP_BEDROCK_MODEL_ID || 'anthropic.claude-3-sonnet-20240229-v1:0'
  };
};
