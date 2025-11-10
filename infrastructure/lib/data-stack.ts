import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';

export class DataStack extends cdk.Stack {
  public readonly stateTable: dynamodb.Table;
  public readonly logsBucket: s3.Bucket;

  constructor(scope: Construct, id: string, props: cdk.StackProps & { env: string }) {
    super(scope, id, props);

    // DynamoDB table for agent state
    this.stateTable = new dynamodb.Table(this, 'AgentStateTable', {
      tableName: `agent-states-${props.env}`,
      partitionKey: { name: 'agent_id', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'timestamp', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      timeToLiveAttribute: 'ttl',
      pointInTimeRecovery: props.env === 'prod',
      removalPolicy: props.env === 'prod' ? cdk.RemovalPolicy.RETAIN : cdk.RemovalPolicy.DESTROY
    });

    // S3 bucket for logs
    this.logsBucket = new s3.Bucket(this, 'AgentLogsBucket', {
      bucketName: `agent-logs-${props.env}-${cdk.Aws.ACCOUNT_ID}`,
      versioned: props.env === 'prod',
      encryption: s3.BucketEncryption.S3_MANAGED,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      lifecycleRules: [
        {
          id: 'DeleteOldLogs',
          expiration: cdk.Duration.days(props.env === 'prod' ? 90 : 30)
        }
      ],
      removalPolicy: props.env === 'prod' ? cdk.RemovalPolicy.RETAIN : cdk.RemovalPolicy.DESTROY
    });

    new cdk.CfnOutput(this, 'StateTableName', {
      value: this.stateTable.tableName,
      exportName: `AutoDeploy-StateTable-${props.env}`
    });

    new cdk.CfnOutput(this, 'LogsBucketName', {
      value: this.logsBucket.bucketName,
      exportName: `AutoDeploy-LogsBucket-${props.env}`
    });
  }
}
