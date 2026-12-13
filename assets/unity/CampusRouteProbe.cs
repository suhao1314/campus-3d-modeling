using System;
using UnityEngine;
using UnityEngine.AI;

// Attach in an isolated test scene. Feet are world-space marker Transforms.
public sealed class CampusRouteProbe : MonoBehaviour
{
    public Transform[] feet;
    public LayerMask solids;
    public float radius = 0.35f, height = 1.8f;
    public bool requireNavigation = true;
    public int navigationAreas = NavMesh.AllAreas;
    public Transform blockedFrom, blockedTo;
    public Collider expectedWall;

    [ContextMenu("Verify campus route")]
    public void Verify()
    {
        if (feet == null || feet.Length < 2 || solids.value == 0 ||
            radius <= 0 || height < 2 * radius || !blockedFrom || !blockedTo || !expectedWall)
            throw new InvalidOperationException("Set route, wall mask, capsule and negative control");
        Physics.SyncTransforms();
        for (int i = 0; i < feet.Length; i++)
        {
            if (!feet[i]) throw new InvalidOperationException($"Missing marker {i}");
            Vector3 a = feet[i].position;
            CheckOrigin(a);
            if (i == feet.Length - 1) break;
            if (!feet[i+1]) throw new InvalidOperationException($"Missing marker {i+1}");
            Vector3 b = feet[i+1].position;
            var hit = Sweep(a,b);
            if (hit) throw new InvalidOperationException($"Segment {i} blocked by {hit.name}");
            if (!requireNavigation) continue;
            var path = new NavMeshPath();
            if (!NavMesh.CalculatePath(a,b,navigationAreas,path) || path.status != NavMeshPathStatus.PathComplete)
                throw new InvalidOperationException($"No complete NavMesh path on segment {i}");
        }
        CheckOrigin(blockedFrom.position);
        if (Sweep(blockedFrom.position,blockedTo.position) != expectedWall)
            throw new InvalidOperationException("Negative control missed the expected wall");
        Debug.Log($"Campus route OK: {feet.Length-1} segments, wall OK, navigation tested={requireNavigation}");
    }
    void CheckOrigin(Vector3 a)
    {
        if (Physics.CheckCapsule(a+Vector3.up*radius,a+Vector3.up*(height-radius),
            radius,solids,QueryTriggerInteraction.Ignore))
            throw new InvalidOperationException($"Overlapping at {a}");
    }
    Collider Sweep(Vector3 a, Vector3 b)
    {
        Vector3 delta = b-a;
        if (delta.sqrMagnitude < 0.000001f) throw new InvalidOperationException("Repeated marker");
        return Physics.CapsuleCast(a+Vector3.up*radius,a+Vector3.up*(height-radius),radius,
            delta.normalized,out RaycastHit hit,delta.magnitude,solids,QueryTriggerInteraction.Ignore)
            ? hit.collider : null;
    }
}
