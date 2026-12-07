import datetime as dt
import json
import os
import uuid
import oci

def run():
    p = json.loads(os.environ["OCI_WATCH_CONFIG"])
    if p["region"] != "sa-santiago-1":
        raise ValueError("Unexpected region")
    now = dt.datetime.now(dt.timezone.utc)
    if now >= min(dt.datetime.fromisoformat(p["expires_at"].replace("Z","+00:00")), dt.datetime(2027,1,3,tzinfo=dt.timezone.utc)):
        return "stop"
    config = {k:p[k] for k in ("user","tenancy","fingerprint","region")}
    config["key_content"] = os.environ["OCI_WATCH_KEY"]
    oci.config.validate_config(config)
    retry = oci.retry.NoneRetryStrategy()
    compute = oci.core.ComputeClient(config, timeout=(10,150), retry_strategy=retry)
    block = oci.core.BlockstorageClient(config, timeout=(10,45), retry_strategy=retry)
    c,ad = p["compartment_id"],p["availability_domain"]
    instances = oci.pagination.list_call_get_all_results(compute.list_instances,c).data
    volumes = oci.pagination.list_call_get_all_results(block.list_boot_volumes,availability_domain=ad,compartment_id=c).data
    if any(i.lifecycle_state != "TERMINATED" for i in instances) or any(v.lifecycle_state != "TERMINATED" for v in volumes):
        print("Existing resource. Stop for review.")
        return "stop"
    print("Inventory empty; reads succeeded.")
    if os.environ.get("CHECK_ONLY") == "true":
        return "checked"
    detail = oci.core.models.LaunchInstanceDetails(
        availability_domain=ad,compartment_id=c,display_name="cineva-engine",
        shape="VM.Standard.A1.Flex",
        shape_config=oci.core.models.LaunchInstanceShapeConfigDetails(ocpus=2,memory_in_gbs=12),
        source_details=oci.core.models.InstanceSourceViaImageDetails(image_id=p["image_id"],boot_volume_size_in_gbs=100,boot_volume_vpus_per_gb=10),
        create_vnic_details=oci.core.models.CreateVnicDetails(subnet_id=p["subnet_id"],assign_public_ip=True),
        metadata={"ssh_authorized_keys":p["ssh_public_key"]},
        instance_options=oci.core.models.InstanceOptions(are_legacy_imds_endpoints_disabled=True))
    try:
        result=compute.launch_instance(detail,opc_retry_token=str(uuid.uuid4()),retry_strategy=retry)
        print("Launch accepted:",result.data.lifecycle_state)
        return "stop"
    except oci.exceptions.ServiceError as e:
        if e.status==500 and "out of host capacity" in str(e.message).lower():
            print("No host capacity.")
            return "retry"
        print("Launch failed:",e.status,e.code)
        return "error"

if __name__=="__main__":
    try:
        outcome=run()
    except Exception as e:
        print("Stopped:",type(e).__name__)
        outcome="error"
    print("Outcome:",outcome)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:
            f.write("outcome="+outcome+"\n")
    raise SystemExit(1 if outcome=="error" else 0)
