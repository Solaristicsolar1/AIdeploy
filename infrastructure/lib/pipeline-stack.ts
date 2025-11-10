import * as cdk from 'aws-cdk-lib';
import * as codebuild from 'aws-cdk-lib/aws-codebuild';
import * as codepipeline from 'aws-cdk-lib/aws-codepipeline';
import * as codepipeline_actions from 'aws-cdk-lib/aws-codepipeline-actions';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';

export class PipelineStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: cdk.StackProps & {
    env: string;
    ecsService: ecs.FargateService;
  }) {
    super(scope, id, props);

    // Artifacts bucket
    const artifactsBucket = new s3.Bucket(this, 'ArtifactsBucket', {
      bucketName: `autodeploy-artifacts-${props.env}-${cdk.Aws.ACCOUNT_ID}`,
      encryption: s3.BucketEncryption.S3_MANAGED,
      removalPolicy: cdk.RemovalPolicy.DESTROY
    });

    // CodeBuild projects
    const lintProject = new codebuild.Project(this, 'LintProject', {
      projectName: `autodeploy-lint-${props.env}`,
      source: codebuild.Source.gitHub({
        owner: 'your-org',
        repo: 'autodeploy-ai',
        webhook: true,
        webhookFilters: [
          codebuild.FilterGroup.inEventOf(codebuild.EventAction.PULL_REQUEST_CREATED)
        ]
      }),
      environment: {
        buildImage: codebuild.LinuxBuildImage.STANDARD_7_0,
        computeType: codebuild.ComputeType.SMALL
      },
      buildSpec: codebuild.BuildSpec.fromObject({
        version: '0.2',
        phases: {
          install: {
            'runtime-versions': { python: '3.11' }
          },
          pre_build: {
            commands: [
              'pip install flake8 black mypy',
              'pip install -r requirements.txt'
            ]
          },
          build: {
            commands: [
              'flake8 agents/ mcp_server/',
              'black --check agents/ mcp_server/',
              'mypy agents/ mcp_server/'
            ]
          }
        }
      })
    });

    const testProject = new codebuild.Project(this, 'TestProject', {
      projectName: `autodeploy-test-${props.env}`,
      environment: {
        buildImage: codebuild.LinuxBuildImage.STANDARD_7_0,
        computeType: codebuild.ComputeType.SMALL
      },
      buildSpec: codebuild.BuildSpec.fromObject({
        version: '0.2',
        phases: {
          install: {
            'runtime-versions': { python: '3.11' }
          },
          pre_build: {
            commands: [
              'pip install pytest pytest-cov',
              'pip install -r requirements.txt'
            ]
          },
          build: {
            commands: [
              'pytest agents/test_*.py --cov=agents --cov-report=xml',
              'pytest mcp_server/test_*.py --cov=mcp_server --cov-report=xml'
            ]
          }
        },
        reports: {
          coverage: {
            files: ['coverage.xml'],
            'file-format': 'COBERTURAXML'
          }
        }
      })
    });

    const buildProject = new codebuild.Project(this, 'BuildProject', {
      projectName: `autodeploy-build-${props.env}`,
      environment: {
        buildImage: codebuild.LinuxBuildImage.STANDARD_7_0,
        computeType: codebuild.ComputeType.SMALL,
        privileged: true
      },
      environmentVariables: {
        AWS_DEFAULT_REGION: { value: cdk.Aws.REGION },
        AWS_ACCOUNT_ID: { value: cdk.Aws.ACCOUNT_ID },
        IMAGE_REPO_NAME: { value: `autodeploy-${props.env}` },
        IMAGE_TAG: { value: 'latest' }
      },
      buildSpec: codebuild.BuildSpec.fromObject({
        version: '0.2',
        phases: {
          pre_build: {
            commands: [
              'echo Logging in to Amazon ECR...',
              'aws ecr get-login-password --region $AWS_DEFAULT_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com'
            ]
          },
          build: {
            commands: [
              'echo Build started on `date`',
              'docker build -t $IMAGE_REPO_NAME:$IMAGE_TAG .',
              'docker tag $IMAGE_REPO_NAME:$IMAGE_TAG $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG'
            ]
          },
          post_build: {
            commands: [
              'echo Build completed on `date`',
              'docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com/$IMAGE_REPO_NAME:$IMAGE_TAG'
            ]
          }
        }
      })
    });

    // Grant ECR permissions
    buildProject.addToRolePolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: [
        'ecr:BatchCheckLayerAvailability',
        'ecr:GetDownloadUrlForLayer',
        'ecr:BatchGetImage',
        'ecr:GetAuthorizationToken',
        'ecr:PutImage',
        'ecr:InitiateLayerUpload',
        'ecr:UploadLayerPart',
        'ecr:CompleteLayerUpload'
      ],
      resources: ['*']
    }));

    // Deploy project
    const deployProject = new codebuild.Project(this, 'DeployProject', {
      projectName: `autodeploy-deploy-${props.env}`,
      environment: {
        buildImage: codebuild.LinuxBuildImage.STANDARD_7_0,
        computeType: codebuild.ComputeType.SMALL
      },
      buildSpec: codebuild.BuildSpec.fromObject({
        version: '0.2',
        phases: {
          install: {
            'runtime-versions': { nodejs: '18' }
          },
          pre_build: {
            commands: [
              'npm install -g aws-cdk',
              'cd infrastructure',
              'npm install'
            ]
          },
          build: {
            commands: [
              `cdk deploy --context env=${props.env} --require-approval never`
            ]
          }
        }
      })
    });

    // Grant CDK permissions
    deployProject.addToRolePolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: ['*'],
      resources: ['*']
    }));

    // Pipeline artifacts
    const sourceOutput = new codepipeline.Artifact();
    const lintOutput = new codepipeline.Artifact();
    const testOutput = new codepipeline.Artifact();
    const buildOutput = new codepipeline.Artifact();

    // Main pipeline
    new codepipeline.Pipeline(this, 'DeploymentPipeline', {
      pipelineName: `autodeploy-${props.env}`,
      artifactBucket: artifactsBucket,
      stages: [
        {
          stageName: 'Source',
          actions: [
            new codepipeline_actions.GitHubSourceAction({
              actionName: 'GitHub_Source',
              owner: 'your-org',
              repo: 'autodeploy-ai',
              branch: props.env === 'prod' ? 'main' : 'develop',
              oauthToken: cdk.SecretValue.secretsManager('github-token'),
              output: sourceOutput
            })
          ]
        },
        {
          stageName: 'Quality',
          actions: [
            new codepipeline_actions.CodeBuildAction({
              actionName: 'Lint',
              project: lintProject,
              input: sourceOutput,
              outputs: [lintOutput]
            }),
            new codepipeline_actions.CodeBuildAction({
              actionName: 'Test',
              project: testProject,
              input: sourceOutput,
              outputs: [testOutput]
            })
          ]
        },
        {
          stageName: 'Build',
          actions: [
            new codepipeline_actions.CodeBuildAction({
              actionName: 'Build_Docker',
              project: buildProject,
              input: sourceOutput,
              outputs: [buildOutput]
            })
          ]
        },
        {
          stageName: 'Deploy',
          actions: [
            new codepipeline_actions.CodeBuildAction({
              actionName: 'Deploy_CDK',
              project: deployProject,
              input: sourceOutput
            })
          ]
        }
      ]
    });
  }
}
