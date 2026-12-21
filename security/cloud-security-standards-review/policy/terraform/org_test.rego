package main

good_tags := {"owner": "payments-team", "data_classification": "confidential"}

test_ssh_open_is_denied {
  deny["[CCM IVS-03] [NIST SC-7] [CIS AWS 5.2] aws_security_group.x allows SSH from 0.0.0.0/0"] with input as {
    "resource_changes": [{
      "address": "aws_security_group.x",
      "type": "aws_security_group",
      "change": {"after": {"tags": good_tags, "ingress": [{"from_port": 22, "to_port": 22, "cidr_blocks": ["0.0.0.0/0"]}]}}
    }]
  }
}

test_https_internal_is_allowed {
  count(deny) == 0 with input as {
    "resource_changes": [{
      "address": "aws_security_group.x",
      "type": "aws_security_group",
      "change": {"after": {"tags": good_tags, "ingress": [{"from_port": 443, "to_port": 443, "cidr_blocks": ["10.0.0.0/16"]}]}}
    }]
  }
}

test_missing_tag_is_denied {
  deny["[CCM DSP-04] [NIST CM-8] aws_ebs_volume.d is missing mandatory tag 'data_classification'"] with input as {
    "resource_changes": [{
      "address": "aws_ebs_volume.d",
      "type": "aws_ebs_volume",
      "change": {"after": {"encrypted": true, "tags": {"owner": "x"}}}
    }]
  }
}

test_iam_wildcard_string_is_denied {
  deny["[CCM IAM-05] [NIST AC-6] [CIS AWS 1.16] aws_iam_policy.p grants wildcard action \"*\""] with input as {
    "resource_changes": [{
      "address": "aws_iam_policy.p",
      "type": "aws_iam_policy",
      "change": {"after": {"policy": "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"*\",\"Resource\":\"*\"}]}"}}
    }]
  }
}

test_iam_wildcard_list_is_denied {
  deny["[CCM IAM-05] [NIST AC-6] [CIS AWS 1.16] aws_iam_policy.p grants wildcard action \"*\""] with input as {
    "resource_changes": [{
      "address": "aws_iam_policy.p",
      "type": "aws_iam_policy",
      "change": {"after": {"policy": "{\"Statement\":[{\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\",\"*\"],\"Resource\":\"*\"}]}"}}
    }]
  }
}

test_iam_scoped_is_allowed {
  count(deny) == 0 with input as {
    "resource_changes": [{
      "address": "aws_iam_policy.p",
      "type": "aws_iam_policy",
      "change": {"after": {"policy": "{\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"s3:GetObject\",\"Resource\":\"arn:aws:s3:::b/*\"}]}"}}
    }]
  }
}
