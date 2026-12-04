package memory

import "context"

// ConditionalStore is an optional host maintenance port; the Day32 Store and
// Day33 Recall/GenerateWithMemory contracts remain unchanged. A false result
// means the exact expected record is no longer present. It is not an I/O error.
type ConditionalStore interface {
	Store
	ReplaceIfCurrent(ctx context.Context, expected, replacement Entry) (bool, error)
	InvalidateIfCurrent(ctx context.Context, expected Entry) (bool, error)
}

var _ ConditionalStore = (*MemoryStore)(nil)

// ReplaceIfCurrent compares the entire Entry under the same mutex as Put/Get.
// Only a strictly newer revision of the same conversation and exact key is
// accepted. Source revision is NOT a storage generation or a fencing token.
func (s *MemoryStore) ReplaceIfCurrent(ctx context.Context, expected, replacement Entry) (bool, error) {
	if err := checkContext(ctx); err != nil {
		return false, err
	}
	if !validEntry(expected) || !validEntry(replacement) ||
		expected.Key != replacement.Key ||
		expected.Source.ConversationID != replacement.Source.ConversationID ||
		replacement.Source.Revision <= expected.Source.Revision {
		return false, ErrInvalidEntry
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if err := ctx.Err(); err != nil {
		return false, err
	}
	current, ok := s.entries[expected.Key]
	if !ok || current != expected {
		return false, nil
	}
	s.entries[expected.Key] = replacement
	return true, nil
}

// InvalidateIfCurrent deletes precisely the observed record; a late invalidator
// cannot delete a different replacement. Identical record recreation (ABA) and
// durable deletion are outside this in-memory example's guarantees.
func (s *MemoryStore) InvalidateIfCurrent(ctx context.Context, expected Entry) (bool, error) {
	if err := checkContext(ctx); err != nil {
		return false, err
	}
	if !validEntry(expected) {
		return false, ErrInvalidEntry
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if err := ctx.Err(); err != nil {
		return false, err
	}
	current, ok := s.entries[expected.Key]
	if !ok || current != expected {
		return false, nil
	}
	delete(s.entries, expected.Key)
	return true, nil
}
