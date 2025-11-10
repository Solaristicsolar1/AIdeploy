import * as cdk from 'aws-cdk-lib';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as logs from 'aws-cdk-lib/aws-logs';
import * as apigateway from 'aws-cdk-lib/aws-apigateway';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';

export class ComputeStack extends cdk.Stack {
  public readonly ecsService: ecs.FargateService;

  constructor(scope: Construct, id: string, props: cdk.StackProps & {
    env: string;
    vpc: ec2.Vpc;
    stateTable: dynamodb.Table;
    logsBucket: s3.Bucket;
  }) {
    super(scope, id, props);

    // ECS Cluster
    const cluster = new ecs.Cluster(this, 'AgentCluster', {
      vpc: props.vpc,
      clusterName: `autodeploy-${props.env}`
    });

    // Task execution role
    const executionRole = new iam.Role(this, 'TaskExecutionRole', {
      assumedBy: new iam.ServicePrincipal('ecs-tasks.amazonaws.com'),
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName('service-role/AmazonECSTaskExecutionRolePolicy')
      ]
    });

    // Task role with least privilege
    const taskRole = new iam.Role(this, 'AgentTaskRole', {
      assumedBy: new iam.ServicePrincipal('ecs-tasks.amazonaws.com'),
      inlinePolicies: {
        AgentPermissions: new iam.PolicyDocument({
          statements: [
            new iam.PolicyStatement({
              effect: iam.Effect.ALLOW,
              actions: [
                'dynamodb:GetItem',
                'dynamodb:PutItem',
                'dynamodb:Query',
                'dynamodb:UpdateItem'
              ],
              resources: [props.stateTable.tableArn]
            }),
            new iam.PolicyStatement({
              effect: iam.Effect.ALLOW,
              actions: [
                's3:GetObject',
                's3:PutObject'
              ],
              resources: [`${props.logsBucket.bucketArn}/*`]
            }),
            new iam.PolicyStatement({
              effect: iam.Effect.ALLOW,
              actions: [
                'bedrock:InvokeModel'
              ],
              resources: ['*']
            })
          ]
        })
      }
    });

    // Task definition
    const taskDefinition = new ecs.FargateTaskDefinition(this, 'AgentTaskDef', {
      memoryLimitMiB: 1024,
      cpu: 512,
      executionRole,
      taskRole
    });

    // Container definition
    const container = taskDefinition.addContainer('AgentContainer', {
      image: ecs.ContainerImage.fromRegistry('nginx:latest'), // Placeholder
      environment: {
        ENV: props.env,
        DYNAMODB_TABLE: props.stateTable.tableName,
        S3_BUCKET: props.logsBucket.bucketName
      },
      logging: ecs.LogDrivers.awsLogs({
        streamPrefix: 'agent',
        logGroup: new logs.LogGroup(this, 'AgentLogGroup', {
          logGroupName: `/ecs/autodeploy-${props.env}`,
          retention: props.env === 'prod' ? logs.RetentionDays.ONE_MONTH : logs.RetentionDays.ONE_WEEK,
          removalPolicy: cdk.RemovalPolicy.DESTROY
        })
      })
    });

    container.addPortMappings({
      containerPort: 8000,
      protocol: ecs.Protocol.TCP
    });

    // ECS Service
    this.ecsService = new ecs.FargateService(this, 'AgentService', {
      cluster,
      taskDefinition,
      desiredCount: props.env === 'prod' ? 2 : 1,
      vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS },
      assignPublicIp: false
    });

    // API Gateway for MCP server
    const api = new apigateway.RestApi(this, 'MCPApi', {
      restApiName: `autodeploy-mcp-${props.env}`,
      description: 'MCP Server API',
      deployOptions: {
        stageName: props.env
      }
    });

    // MCP endpoints
    const tools = api.root.addResource('tools');
    
    ['aws', 'github', 'pipeline', 'log'].forEach(tool => {
      const toolResource = tools.addResource(tool);
      toolResource.addMethod('POST', new apigateway.MockIntegration({
        integrationResponses: [{
          statusCode: '200',
          responseTemplates: {
            'application/json': '{"message": "Tool endpoint placeholder"}'
          }
        }]
      }), {
        methodResponses: [{ statusCode: '200' }]
      });
    });

    new cdk.CfnOutput(this, 'ApiEndpoint', {
      value: api.url,
      exportName: `AutoDeploy-API-${props.env}`
    });

    new cdk.CfnOutput(this, 'ECSServiceArn', {
      value: this.ecsService.serviceArn,
      exportName: `AutoDeploy-ECS-${props.env}`
    });
  }
}
