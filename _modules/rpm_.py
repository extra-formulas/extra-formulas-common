#! python
"""Extended rpm execution module.
This module implements extra execution actions related to the rpm module.

GPG keys are inspected by importing them into a throwaway RPM database, so the key names always match what the local rpm would produce (short key ID on RPM 4, full fingerprint on RPM 6) and any key format that rpm understands (like OpenPGP v6) is supported, without depending on GnuPG.

Version: 0.2.0

TODO:
- everything

Refs:
"""

from contextlib import contextmanager
from logging import getLogger
from urllib.parse import urlparse

LOGGER = getLogger(__name__)

QUERY_FORMAT = '%{NAME}-%{VERSION}-%{RELEASE}\t%{SUMMARY}\n'


@contextmanager
def _local_key_file(key_file=None, key_content=None):
	"""Local key file
	Provide a local path for the key, whatever its source: a plain path, a file:// URL, any URL supported by cp.cache_file (salt://, http://, https://, ftp://, ...) or the key content itself (written to a temp file that's removed afterwards).
	"""

	if (key_file is None) == (key_content is None):
		raise ValueError('You must provide either the path/URL of a key file or the key content, but not both')

	temp_file = None
	try:
		if key_content is not None:
			temp_file = __salt__['temp.file']()
			__salt__['file.write'](temp_file, key_content)
			yield temp_file
		else:
			parsed = urlparse(key_file)
			if not parsed.scheme:
				yield key_file
			elif parsed.scheme == 'file':
				yield parsed.path
			else:
				cached = __salt__['cp.cache_file'](key_file)
				if not cached:
					raise RuntimeError('Unable to retrieve the key from: {}'.format(key_file))
				yield cached
	finally:
		if temp_file is not None:
			__salt__['file.remove'](temp_file)


def _query_gpg_keys(*params, key_name='gpg-pubkey'):
	"""Query GPG keys
	Return the GPG keys matching key_name, as a dict of rpm name -> summary. Extra params (like --dbpath) are passed to rpm.
	"""

	result = run(*params, '-q', key_name, '--qf', QUERY_FORMAT)
	if result['retcode']:
		return {}
	return dict(key_line.split('\t', maxsplit=1) for key_line in result['stdout'].splitlines())


def key_details(key_file=None, key_content=None):
	"""Key details
	Return the keys contained in a key file (path or URL) or content, as a dict of rpm name -> summary, the same format as list_gpg_keys. The keys are imported into a throwaway RPM database, so the names are exactly the ones that the system database would use.
	"""

	with _local_key_file(key_file=key_file, key_content=key_content) as local_file:
		dbpath = __salt__['temp.dir']()
		try:
			for params in (('--initdb',), ('--import', local_file)):
				result = run('--dbpath', dbpath, *params)
				if result['retcode']:
					raise RuntimeError('Unable to read the key with rpm: {}'.format(result['stderr'] or result['stdout']))
			keys = _query_gpg_keys('--dbpath', dbpath)
		finally:
			__salt__['file.remove'](dbpath)

	if not keys:
		raise RuntimeError('No keys found in: {}'.format(key_file if key_file is not None else 'the provided content'))
	return keys


def import_gpg_key(key_file=None, key_content=None):
	"""Import GPG key
	Import the supplied key file (path or URL) or content to the RPM database. Return the sorted list of rpm names of the keys it contains.
	"""

	with _local_key_file(key_file=key_file, key_content=key_content) as local_file:
		keys = key_details(key_file=local_file)
		LOGGER.debug('Importing GPG keys to RPM: %s', local_file)
		result = run('--import', local_file)
		if result['retcode']:
			raise RuntimeError(result['stderr'] or result['stdout'])

	installed = list_gpg_keys()
	missing = sorted(key for key in keys if key not in installed)
	if missing:
		raise RuntimeError('Key import went sideways, these keys are not in the RPM database: {}'.format(', '.join(missing)))
	return sorted(keys)


def list_gpg_keys(key_id=None):
	"""List GPG keys
	Return the GPG keys on the RPM database and their descriptions, as a dict of rpm name -> summary.
	"""

	key_name = 'gpg-pubkey'
	if key_id is not None:
		key_name = '-'.join((key_name, key_id))
	LOGGER.debug('Listing imported GPG keys')
	return _query_gpg_keys(key_name=key_name)


def remove_gpg_key(key_id=None, key_file=None, key_content=None):
	"""Remove GPG key
	Remove a key from the RPM database, identified by its rpm ID (the part after "gpg-pubkey-"), or the keys contained in a key file (path or URL) or content. Return the sorted list of rpm names removed.
	"""

	if [key_id, key_file, key_content].count(None) != 2:
		raise ValueError('You must provide exactly one of: the ID of a key, the path/URL of a key file or the key content')

	if key_id is not None:
		targets = list_gpg_keys(key_id=key_id)
		if not targets:
			raise RuntimeError("The key is not installed, can't remove it")
		elif len(targets) > 1:
			raise RuntimeError("There are multiple keys installed with the same ID, can't tell which one should be removed")
	else:
		installed = list_gpg_keys()
		targets = [key for key in key_details(key_file=key_file, key_content=key_content) if key in installed]
		if not targets:
			raise RuntimeError("None of the keys are installed, can't remove them")

	removed = []
	for rpm_key in sorted(targets):
		LOGGER.debug('Removing GPG key from RPM: %s', rpm_key)
		result = run('-e', rpm_key)
		if result['retcode']:
			raise RuntimeError('Unable to remove {} (removed so far: {}): {}'.format(rpm_key, removed, result['stderr'] or result['stdout']))
		removed.append(rpm_key)

	return removed


def run(*params, **kwargs):
	"""Run rpm command
	Run the rpm command (without a shell) and return the cmd.run_all result.
	"""

	kwparams = ['--{}={}'.format(key, value) for key, value in kwargs.items() if not key.startswith('_')]
	command = ['rpm', *params, *kwparams]

	LOGGER.debug('Running command: %s', command)
	return __salt__['cmd.run_all'](command, python_shell=False, ignore_retcode=True)
