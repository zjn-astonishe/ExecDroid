"""
Action dataclass for recorded mobile automation trajectories.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class Action:
    """Represents a single action in the trajectory.
    
    Attributes:
        action_type: Specific action category (e.g., 'click', 'long_press', 'type', 'swipe')
        resource_id: Resource ID of the target element (mapped from index)
        class_name: Class name of the target element (mapped from index)
        content: Text content of the target element (mapped from index)
        input_text: Input text for text entry actions
        package: Package name for app launch actions
    """
    action_type: str
    
    # Element properties
    resource_id: Optional[str] = None
    class_name: Optional[str] = None
    content: Optional[str] = None
    state: Optional[str] = None

    # For 'type' action
    input_text: Optional[str] = None
    clear: Optional[str] = None
    
    # For 'open_app' action
    package: Optional[str] = None
    
    # For 'swipe' action
    coordinate1: Optional[List[int]] = field(default_factory=list)  # For swipe start
    coordinate2: Optional[List[int]] = field(default_factory=list)  # For swipe end

    duration: Optional[float] = None  # For swipe duration in ms or wait for duration

    # For 'system_button' action
    button: Optional[str] = None

    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Action':
        """Create Action from dictionary"""
        return cls(
            action_type=data.get('action_type', ''),
            resource_id=data.get('resource_id'),
            class_name=data.get('class_name'),
            content=data.get('content'),
            state=data.get('state_desc'),
            input_text=data.get('input_text'),
            package=data.get('package'),
            coordinate1=data.get('coordinate1'),
            coordinate2=data.get('coordinate2'),
            duration=data.get('duration'),
            button=data.get('button'),
            clear=data.get('clear'),
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert Action to dictionary"""
        result = {
            'action_type': self.action_type,
        }
        if self.resource_id:
            result['resource_id'] = self.resource_id
        if self.class_name:
            result['class_name'] = self.class_name
        if self.content:
            result['content'] = self.content
        if self.state:
            result['state'] = self.state
        if self.input_text:
            result['input_text'] = self.input_text
        if self.clear:
            result['clear'] = self.clear
        if self.package:
            result['package'] = self.package
        if self.coordinate1:
            result['coordinate1'] = self.coordinate1
        if self.coordinate2:
            result['coordinate2'] = self.coordinate2
        if self.duration:
            result['duration'] = self.duration
        if self.button:
            result['button'] = self.button

        return result
