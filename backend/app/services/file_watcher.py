import asyncio
from pathlib import Path
from typing import Dict, Set
from watchfiles import awatch, Change
from app.core.events import EventManager
from app.services.change_analyzer import ChangeAnalyzer
from app.services.decision_engine import DecisionEngine
from app.services.jolt_generator import JoltGenerator
from app.services.validation_service import ValidationService
from app.services.metadata_manager import MetadataManager
from app.utils.logger import get_logger

logger = get_logger(__name__)

class FileWatcherAgent:
    """
    Autonomous agent that monitors file system and triggers transformations
    """
    
    def __init__(
        self,
        workspace_path: Path,
        event_manager: EventManager,
        change_analyzer: ChangeAnalyzer,
        decision_engine: DecisionEngine,
        jolt_generator: JoltGenerator,
        validation_service: ValidationService,
        metadata_manager: MetadataManager
    ):
        self.workspace = workspace_path
        self.inputs_dir = workspace_path / "inputs"
        self.targets_dir = workspace_path / "targets"
        self.jolt_dir = workspace_path / "jolt_specs"
        self.metadata_dir = workspace_path / "metadata"
        
        self.event_manager = event_manager
        self.change_analyzer = change_analyzer
        self.decision_engine = decision_engine
        self.jolt_generator = jolt_generator
        self.validation_service = validation_service
        self.metadata_manager = metadata_manager
        
        # Track files being processed to avoid duplicates
        self.processing: Set[str] = set()
        
        # Debounce delay (seconds)
        self.debounce_delay = 2.0
        
        # Pending changes for debouncing
        self.pending_changes: Dict[str, asyncio.Task] = {}
    
    async def start(self):
        """Start monitoring file system"""
        logger.info(f"🔍 Agent started - Monitoring {self.workspace}")
        
        await self.event_manager.broadcast({
            "type": "agent:started",
            "message": "File watcher agent is now active",
            "watching": [
                str(self.inputs_dir),
                str(self.targets_dir)
            ]
        })
        
        # Watch both directories
        async for changes in awatch(
            self.inputs_dir,
            self.targets_dir,
            watch_filter=lambda change, path: path.endswith('.json')
        ):
            await self._handle_changes(changes)
    
    async def _handle_changes(self, changes):
        """Process file system changes"""
        for change_type, path_str in changes:
            path = Path(path_str)
            
            # Ignore files being processed
            if str(path) in self.processing:
                continue
            
            # Debounce: cancel previous task and schedule new one
            file_key = str(path)
            if file_key in self.pending_changes:
                self.pending_changes[file_key].cancel()
            
            # Schedule processing after debounce delay
            task = asyncio.create_task(
                self._debounced_process(change_type, path)
            )
            self.pending_changes[file_key] = task
    
    async def _debounced_process(self, change_type: Change, path: Path):
        """Process after debounce delay"""
        await asyncio.sleep(self.debounce_delay)
        
        try:
            if change_type in (Change.added, Change.modified):
                await self._process_file_change(path)
        except Exception as e:
            logger.error(f"Error processing {path}: {e}")
            await self.event_manager.broadcast({
                "type": "agent:error",
                "file": str(path),
                "error": str(e)
            })
    
    async def _process_file_change(self, path: Path):
        """Main processing logic for file changes"""
        
        # Mark as processing
        self.processing.add(str(path))
        
        try:
            file_name = path.stem
            file_dir = path.parent.name
            
            logger.info(f"📄 Detected change: {path}")
            
            await self.event_manager.broadcast({
                "type": "agent:file_detected",
                "file": str(path),
                "directory": file_dir,
                "action": "analyzing"
            })
            
            # Handle target file changes (main focus)
            if file_dir == "targets":
                await self._handle_target_change(path)
            
            # Handle input file changes
            elif file_dir == "inputs":
                await self._handle_input_change(path)
        
        finally:
            # Remove from processing set
            self.processing.discard(str(path))
    
    async def _handle_target_change(self, target_path: Path):
        """
        CORE AGENT LOGIC: Handle target JSON modification
        This is where adaptive transformation happens!
        """
        
        # Extract use case and version from filename
        # Example: kyc_target_v2.json -> use_case=kyc, version=2
        parts = target_path.stem.split('_')
        use_case = parts[0]
        version = int(parts[-1].replace('v', '')) if 'v' in parts[-1] else 1
        
        logger.info(f"🎯 Target changed: {use_case} v{version}")
        
        # Find corresponding input file
        input_path = self.inputs_dir / f"{use_case}_input_v1.json"
        if not input_path.exists():
            logger.error(f"❌ No input file found for {use_case}")
            return
        
        # Find previous target version (if exists)
        prev_version = version - 1
        prev_target_path = None
        if prev_version > 0:
            prev_target_path = self.targets_dir / f"{use_case}_target_v{prev_version}.json"
        
        # Find previous JOLT spec (if exists)
        prev_jolt_path = None
        if prev_version > 0:
            prev_jolt_path = self.jolt_dir / f"{use_case}_v{prev_version}.jolt.json"
        
        # Load JSONs
        from app.utils.json_utils import load_json, save_json
        
        input_json = await load_json(input_path)
        target_json = await load_json(target_path)
        prev_target_json = await load_json(prev_target_path) if prev_target_path and prev_target_path.exists() else None
        prev_jolt = await load_json(prev_jolt_path) if prev_jolt_path and prev_jolt_path.exists() else None
        
        # STEP 1: Analyze changes
        logger.info("🔬 Analyzing changes...")
        
        await self.event_manager.broadcast({
            "type": "agent:analyzing",
            "use_case": use_case,
            "version": version
        })
        
        analysis = await self.change_analyzer.analyze(
            old_json=prev_target_json or {},
            new_json=target_json,
            input_json=input_json
        )
        
        logger.info(f"📊 Analysis complete: confidence={analysis['confidence']:.2f}, breaking={analysis['breaking']}")
        
        # STEP 2: Make decision
        decision = await self.decision_engine.decide(
            confidence=analysis['confidence'],
            breaking=analysis['breaking'],
            impact=analysis['impact'],
            changes=analysis['changes']
        )
        
        logger.info(f"🤔 Decision: {decision['action']}")
        
        await self.event_manager.broadcast({
            "type": "agent:decision_made",
            "use_case": use_case,
            "decision": decision['action'],
            "confidence": analysis['confidence'],
            "changes": analysis['changes']
        })
        
        # STEP 3: Execute action based on decision
        if decision['action'] == 'auto_update':
            await self._auto_update_jolt(
                use_case=use_case,
                version=version,
                input_json=input_json,
                target_json=target_json,
                prev_jolt=prev_jolt,
                analysis=analysis
            )
        
        elif decision['action'] == 'manual_review':
            await self._flag_for_manual_review(
                use_case=use_case,
                version=version,
                analysis=analysis,
                decision=decision
            )
        
        elif decision['action'] == 'suggest_with_approval':
            await self._suggest_jolt_update(
                use_case=use_case,
                version=version,
                input_json=input_json,
                target_json=target_json,
                prev_jolt=prev_jolt,
                analysis=analysis
            )
    
    async def _auto_update_jolt(
        self,
        use_case: str,
        version: int,
        input_json: dict,
        target_json: dict,
        prev_jolt: dict,
        analysis: dict
    ):
        """Automatically generate and save updated JOLT spec"""
        
        logger.info(f"🤖 Auto-updating JOLT for {use_case} v{version}")
        
        await self.event_manager.broadcast({
            "type": "agent:generating_jolt",
            "use_case": use_case,
            "version": version
        })
        
        # STEP 4: Generate new JOLT spec
        new_jolt = await self.jolt_generator.generate(
            input_json=input_json,
            target_json=target_json,
            previous_jolt=prev_jolt,
            changes=analysis['changes'],
            context=f"Adaptive update for {use_case} v{version}"
        )
        
        # STEP 5: Validate JOLT
        logger.info("✅ Validating JOLT spec...")
        
        validation_result = await self.validation_service.validate_jolt(
            jolt_spec=new_jolt,
            input_samples=[input_json],
            target_schema=target_json
        )
        
        if not validation_result['passed']:
            logger.error(f"❌ Validation failed: {validation_result['errors']}")
            
            await self.event_manager.broadcast({
                "type": "agent:validation_failed",
                "use_case": use_case,
                "version": version,
                "errors": validation_result['errors']
            })
            
            # Fall back to manual review
            await self._flag_for_manual_review(
                use_case=use_case,
                version=version,
                analysis=analysis,
                decision={"reason": "Validation failed"}
            )
            return
        
        # STEP 6: Save JOLT spec
        from app.utils.json_utils import save_json
        
        jolt_path = self.jolt_dir / f"{use_case}_v{version}.jolt.json"
        await save_json(jolt_path, new_jolt)
        
        logger.info(f"💾 Saved JOLT spec: {jolt_path}")
        
        # STEP 7: Update metadata
        await self.metadata_manager.record_transformation(
            transformation_id=f"{use_case}_{version}",
            use_case=use_case,
            version=version,
            input_file=f"inputs/{use_case}_input_v1.json",
            target_file=f"targets/{use_case}_target_v{version}.json",
            jolt_file=f"jolt_specs/{use_case}_v{version}.jolt.json",
            trigger="target_modified",
            auto_updated=True,
            confidence=analysis['confidence'],
            changes=analysis['changes'],
            validation_result=validation_result
        )
        
        # STEP 8: Broadcast success
        await self.event_manager.broadcast({
            "type": "agent:auto_updated",
            "use_case": use_case,
            "version": version,
            "jolt_path": str(jolt_path),
            "changes": analysis['changes'],
            "validation": validation_result
        })
        
        logger.info(f"✨ Auto-update complete for {use_case} v{version}")
    
    async def _flag_for_manual_review(
        self,
        use_case: str,
        version: int,
        analysis: dict,
        decision: dict
    ):
        """Flag transformation for manual review"""
        
        logger.warning(f"⚠️ Manual review required for {use_case} v{version}")
        
        await self.event_manager.broadcast({
            "type": "agent:manual_review_required",
            "use_case": use_case,
            "version": version,
            "reason": decision.get('reason', 'Low confidence or breaking changes'),
            "analysis": analysis,
            "recommendation": decision.get('recommendation', 'Review changes before applying')
        })
    
    async def _suggest_jolt_update(
        self,
        use_case: str,
        version: int,
        input_json: dict,
        target_json: dict,
        prev_jolt: dict,
        analysis: dict
    ):
        """Generate JOLT suggestion and await user approval"""
        
        logger.info(f"💡 Suggesting JOLT update for {use_case} v{version}")
        
        # Generate JOLT but don't save yet
        suggested_jolt = await self.jolt_generator.generate(
            input_json=input_json,
            target_json=target_json,
            previous_jolt=prev_jolt,
            changes=analysis['changes'],
            context=f"Suggested update for {use_case} v{version}"
        )
        
        await self.event_manager.broadcast({
            "type": "agent:jolt_suggested",
            "use_case": use_case,
            "version": version,
            "suggested_jolt": suggested_jolt,
            "analysis": analysis,
            "action_required": "User approval needed"
        })
    
    async def _handle_input_change(self, input_path: Path):
        """Handle input JSON changes (less critical than target changes)"""
        
        logger.info(f"📥 Input file changed: {input_path}")
        
        await self.event_manager.broadcast({
            "type": "agent:input_detected",
            "file": str(input_path),
            "action": "Monitoring for corresponding target file"
        })