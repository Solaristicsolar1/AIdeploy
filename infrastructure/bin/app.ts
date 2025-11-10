#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { NetworkStack } from '../lib/network-stack';
import { DataStack } from '../lib/data-stack';
import { ComputeStack } from '../lib/compute-stack';
import { PipelineStack } from '../lib/pipeline-stack';

const app = new cdk.App();
const env = app.node.tryGetContext('env') || 'staging';

const networkStack = new NetworkStack(app, `AutoDeploy-Network-${env}`, { env });
const dataStack = new DataStack(app, `AutoDeploy-Data-${env}`, { env });
const computeStack = new ComputeStack(app, `AutoDeploy-Compute-${env}`, {
  env,
  vpc: networkStack.vpc,
  stateTable: dataStack.stateTable,
  logsBucket: dataStack.logsBucket
});

new PipelineStack(app, `AutoDeploy-Pipeline-${env}`, {
  env,
  ecsService: computeStack.ecsService
});
