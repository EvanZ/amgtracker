"""Explicit provisioning for the private review-request queue."""
import argparse
import json
import boto3

parser=argparse.ArgumentParser()
parser.add_argument('--role',required=True)
parser.add_argument('--region',default='us-west-1')
parser.add_argument('--apply',action='store_true')
args=parser.parse_args()
plan={'region':args.region,'queues':['amgtracker-review-updates','amgtracker-review-updates-dead'],
      'retention_days':14,'encryption':'SQS managed','role':args.role,
      'role_policy':'amgtracker-review-queue','permissions':['sqs:SendMessage','sqs:ReceiveMessage','sqs:DeleteMessage','sqs:GetQueueAttributes']}
if not args.apply:
    print(json.dumps(plan,indent=2))
    raise SystemExit()
sqs=boto3.client('sqs',region_name=args.region)
attrs={'MessageRetentionPeriod':'1209600','SqsManagedSseEnabled':'true'}
dead=sqs.create_queue(QueueName=plan['queues'][1],Attributes=attrs)['QueueUrl']
dead_arn=sqs.get_queue_attributes(QueueUrl=dead,AttributeNames=['QueueArn'])['Attributes']['QueueArn']
url=sqs.create_queue(QueueName=plan['queues'][0],Attributes={**attrs,'VisibilityTimeout':'120','RedrivePolicy':json.dumps({'deadLetterTargetArn':dead_arn,'maxReceiveCount':'20'})})['QueueUrl']
arn=sqs.get_queue_attributes(QueueUrl=url,AttributeNames=['QueueArn'])['Attributes']['QueueArn']
policy={'Version':'2012-10-17','Statement':[{'Effect':'Allow','Action':plan['permissions'],'Resource':arn}]}
boto3.client('iam').put_role_policy(RoleName=args.role,PolicyName=plan['role_policy'],PolicyDocument=json.dumps(policy))
print(url)
