# Rockwell References

This repository should not become a mirror of large vendor manuals.

Keep durable local knowledge, proven syntax, and project standards in Git. Use manufacturer manuals when a specific technical question requires them.

## Repository-native reference

### `Rockwell_Ladder_Neutral_Text_Working_Spec.md`

Use this as the local working reference for neutral-text ladder syntax found suitable for the Studio 5000 workflow.

When its guidance conflicts with an observed import/compiler result, record the tested correction in the working spec.

## External/manual references to consult when needed

### Logix 5000 import/export documentation

Use Rockwell's applicable Logix 5000 import/export documentation when implementing or validating L5X/L5K parsing and generation.

Relevant topics include L5X structure, component import/export rules, datatype/tag representation, routine/rung representation, encoding, escaping, and controller/program scope.

Do not place the full manual in Git unless there is a specific approved reason.

### Micro800 instruction references

Micro800/CCW references are not part of the normal CompactLogix/Studio 5000 Adjuvants context.

Keep them outside the active repository corpus unless PLC Helper is explicitly expanded to support Micro800 projects.
